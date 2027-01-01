import base64
import hashlib
import hmac
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from pydantic import SecretStr

from core.config import settings
from khqr.png import _codewords, _matrix
from khqr.tlv import crc
from main import app
from services.bakong_client import bakong_client


class SampleAPI(unittest.TestCase):
    def setUp(self):
        self.api = self.enterContext(TestClient(app))
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(
            patch("services.bakong_client._USAGE_FILE", Path(directory) / "count.json")
        )
        self.enterContext(patch.object(bakong_client, "base_url", "https://bakong.test"))
        self.enterContext(patch.object(bakong_client, "token", "sample"))
        self.enterContext(patch.object(settings, "BAKONG_EMAIL", "demo@example.com"))
        self.enterContext(patch.object(settings, "BAKONG_DAILY_REQUEST_LIMIT", 100))
        self.calls = []
        self.responses = []
        client_class = httpx.AsyncClient

        def respond(request):
            self.calls.append(request)
            return self.responses.pop(0)

        def client(**kwargs):
            return client_class(**kwargs, transport=httpx.MockTransport(respond))

        self.enterContext(patch.object(httpx, "AsyncClient", side_effect=client))

    def test_ten_bakong_operations(self):
        md5 = "a" * 32
        full = "b" * 64
        cases = [
            ("accounts/check", "check_bakong_account", {"accountId": "test@bank"}, True),
            ("deeplinks/generate", "generate_deeplink_by_qr", {"qr": "sample"}, False),
            ("transactions/md5", "check_transaction_by_md5", {"md5": md5}, True),
            ("transactions/hash", "check_transaction_by_hash", {"hash": full}, True),
            (
                "transactions/short-hash",
                "check_transaction_by_short_hash",
                {"hash": full[:8], "currency": "USD", "amount": 1.25},
                True,
            ),
            (
                "transactions/instruction-ref",
                "check_transaction_by_instruction_ref",
                {"instructionRef": "A"},
                True,
            ),
            (
                "transactions/external-ref",
                "check_transaction_by_external_ref",
                {"externalRef": "B"},
                True,
            ),
            ("transactions/md5-list", "check_transaction_by_md5_list", [md5], True),
            ("transactions/hash-list", "check_transaction_by_hash_list", [full], True),
            ("token/renew", "renew_token", {"email": "demo@example.com"}, False),
        ]
        for local, upstream, body, auth in cases:
            with self.subTest(local=local):
                result = {
                    "responseCode": 0,
                    "data": {"token": "renewed"} if local == "token/renew" else None,
                }
                self.responses.append(httpx.Response(200, json=result))
                response = self.api.post("/api/v1/" + local, json=body)
                self.assertEqual(response.status_code, 200)
                sent = self.calls[-1]
                self.assertEqual(str(sent.url), "https://bakong.test/v1/" + upstream)
                self.assertEqual(sent.method, "POST")
                self.assertEqual(json.loads(sent.content), body)
                self.assertEqual(
                    sent.headers.get("Authorization"), "Bearer sample" if auth else None
                )
        self.assertEqual(bakong_client.token, "renewed")

    def test_expired_token_and_not_found(self):
        result = {"responseCode": 1, "responseMessage": "Not found", "errorCode": 11, "data": None}
        self.responses.extend(
            (
                httpx.Response(401),
                httpx.Response(200, json={"responseCode": 0, "data": {"token": "new"}}),
                httpx.Response(200, json=result),
            )
        )
        response = self.api.post("/api/v1/accounts/check", json={"accountId": "test@bank"})
        self.assertEqual(response.json(), result)
        self.assertEqual(self.calls[-1].headers["Authorization"], "Bearer new")

    def test_provider_errors_and_quota(self):
        self.enterContext(patch.object(settings, "BAKONG_DAILY_REQUEST_LIMIT", 1))
        self.responses.append(httpx.Response(200, content=b"<html>"))
        for status in (502, 429):
            response = self.api.post("/api/v1/accounts/check", json={"accountId": "test@bank"})
            self.assertEqual(response.status_code, status)
        self.assertEqual(len(self.calls), 1)

    def test_dynamic_khqr(self):
        data = {
            "account_id": "test@bank",
            "bill_number": "INV-1",
            "amount": "1.25",
            "currency": "USD",
        }
        self.enterContext(patch("khqr.generate.time.time_ns", return_value=1800000000000000000))
        path = "/api/v1/khqr/generate"
        result = self.api.post(path + "?format=json", json=data).json()
        qr = result["qr"]
        self.assertEqual(crc("123456789"), "29B1")
        self.assertEqual(crc(qr[:-4]), qr[-4:])
        self.assertEqual(hashlib.md5(qr.encode(), usedforsecurity=False).hexdigest(), result["md5"])
        self.assertTrue(qr.startswith("00020101021229130009test@bank"))
        self.assertIn("99340013180000000000001131800000900000", qr)
        image = self.api.post(path, json=data)
        self.assertEqual(image.headers["x-khqr-md5"], result["md5"])
        self.assertTrue(image.content.startswith(b"\x89PNG\r\n\x1a\n"))
        merchant = dict(
            data, merchant_id="123", acquiring_bank="Bank", amount="4000", currency="KHR"
        )
        qr = self.api.post(path + "?format=json", json=merchant).json()["qr"]
        self.assertIn("30280009test@bank01031230204Bank", qr)
        self.assertIn("530311654044000", qr)
        for invalid in (
            {"currency": "KHR"},
            {"amount": "0.001"},
            {"amount": "1e99"},
            {"expires_at": 0},
            {"merchant_id": "123"},
            {"account_id": "missing-bank"},
        ):
            self.assertEqual(self.api.post(path, json=data | invalid).status_code, 422)
        self.assertFalse(self.calls)

    def test_qr_matrix_reference(self):
        # Independent byte-mode version 11-L reference fixture with mask zero.
        rows = _matrix(_codewords(b"KHQR test"), 0)
        self.assertEqual(
            hashlib.sha256(b"".join(rows)).hexdigest(),
            "9f6760c0238f9082bb552056d3ace5fb3e632dab14c6418bb854c5ed32a391cc",
        )

    def test_payway_request(self):
        self.enterContext(patch.object(settings, "PAYWAY_BASE_URL", "https://payway.test"))
        self.enterContext(patch.object(settings, "PAYWAY_MERCHANT_ID", "merchant"))
        self.enterContext(patch.object(settings, "PAYWAY_API_KEY", SecretStr("key")))
        result = {
            "status": {"code": "0"},
            "qrString": "original",
            "qrImage": "data:image/png;base64,abc",
        }
        self.responses.append(httpx.Response(200, json=result))
        path = "/api/v1/payway/generate-qr"
        body = {"tran_id": "INV1", "amount": "1.2", "currency": "USD"}
        self.assertEqual(self.api.post(path, json=body).json(), result)
        sent = self.calls[-1]
        self.assertEqual(
            str(sent.url), "https://payway.test/api/payment-gateway/v1/payments/generate-qr"
        )
        fields = json.loads(sent.content)
        self.assertEqual(fields["amount"], "1.20")
        self.assertRegex(fields["req_time"], r"^[0-9]{14}$")
        message = fields["req_time"] + "merchantINV11.20purchaseabapay_khqrUSD15template3_color"
        signature = base64.b64encode(hmac.digest(b"key", message.encode(), "sha512")).decode()
        self.assertEqual(fields["hash"], signature)
        self.assertNotIn("authorization", sent.headers)
        self.assertEqual(self.api.post(path, json=body | {"currency": "KHR"}).status_code, 422)
