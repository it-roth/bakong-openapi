# Bakong Open API sample

A FastAPI test client for the ten operations in the National Bank of Cambodia's production documentation. It also generates dynamic KHQR locally and can request a QR from ABA PayWay. [NBC Open API reference](https://api-bakong.nbc.gov.kh/document)

## Run locally

Use Python 3.12 or later and `uv`. From the project folder, run these PowerShell commands.

```powershell
uv sync --locked
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv run uvicorn main:app --host 127.0.0.1 --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Local KHQR generation works immediately. For bank requests, configure the credentials for your chosen environment in `.env`.

| Setting | Use |
| --- | --- |
| `BAKONG_BASE_URL` | Defaults to `https://sit-api-bakong.nbc.gov.kh`. For production, use `https://api-bakong.nbc.gov.kh`. Existing `.env` values take precedence. |
| `BAKONG_TOKEN` | Bearer token for account and transaction checks. |
| `BAKONG_EMAIL` | Registered email for automatic renewal after an HTTP 401. Renewal updates the running client and retries the original call once. |
| `BAKONG_DAILY_REQUEST_LIMIT` | Local cap on outbound Bakong calls, including renewals and retries. Defaults to 100 per UTC day. The counter persists in `.bakong_usage.json` and supports one Uvicorn worker. |
| `PAYWAY_MERCHANT_ID`, `PAYWAY_API_KEY` | ABA-issued credentials used to sign PayWay requests on the server. |
| `PAYWAY_BASE_URL` | Defaults to `https://checkout-sandbox.payway.com.kh`. |

## Ten Bakong operations

All routes use HTTP POST. Add `/api/v1` before the local path. The last eight operations send the configured bearer token. For a completed HTTP request, inspect Bakong's `responseCode`, `errorCode`, and `data` to distinguish success, a missing transaction, and other business results. [NBC request and response tables](https://api-bakong.nbc.gov.kh/document)

| Local path | NBC path | JSON body |
| --- | --- | --- |
| `/token/renew` | `/v1/renew_token` | `{"email":"you@example.com"}` |
| `/deeplinks/generate` | `/v1/generate_deeplink_by_qr` | `{"qr":"<complete KHQR payload>"}`, optional `sourceInfo` |
| `/transactions/md5` | `/v1/check_transaction_by_md5` | `{"md5":"<MD5 of complete KHQR>"}` |
| `/transactions/hash` | `/v1/check_transaction_by_hash` | `{"hash":"<64-character transaction hash>"}` |
| `/transactions/short-hash` | `/v1/check_transaction_by_short_hash` | `{"hash":"abcd1234","amount":1.25,"currency":"USD"}` |
| `/accounts/check` | `/v1/check_bakong_account` | `{"accountId":"shop@bank"}` |
| `/transactions/instruction-ref` | `/v1/check_transaction_by_instruction_ref` | `{"instructionRef":"INV-001"}` |
| `/transactions/external-ref` | `/v1/check_transaction_by_external_ref` | `{"externalRef":"ORDER-001"}` |
| `/transactions/md5-list` | `/v1/check_transaction_by_md5_list` | JSON array of up to 50 MD5 strings |
| `/transactions/hash-list` | `/v1/check_transaction_by_hash_list` | JSON array of up to 50 full transaction hashes |

## Generate a dynamic KHQR

Use your registered Bakong account ID in place of `shop@bank`. Request JSON to get the payload, its MD5, and both timestamps from one generation. Use that same payload for a deeplink and its MD5 for transaction lookup.

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
$body = @{ account_id='shop@bank'; merchant_name='Demo Shop'; currency='USD'; amount='1.25'; bill_number='INV-001' } | ConvertTo-Json
$qr = Invoke-RestMethod -Method Post -Uri "$api/khqr/generate?format=json" -ContentType application/json -Body $body
$qr
```

To generate a scannable PNG, post the same request body to `/api/v1/khqr/generate` and save the response. Each generation uses a fresh timestamp. The PNG response includes its own lookup digest in `X-KHQR-MD5`.

The encoder implements TLV and CRC-16/CCITT-FALSE, then encodes and renders the QR symbol with the Python standard library. Tag 29 identifies an individual account. Supply both `merchant_id` and `acquiring_bank` to generate tag 30 for a registered merchant. The sample accepts printable ASCII, whole KHR or USD cents, and a future expiry in Unix milliseconds. The default lifetime is 15 minutes. [NBC KHQR content guideline](https://bakong.nbc.gov.kh/download/KHQR/integration/KHQR%20Content%20Guideline%20v.1.3.pdf) · [NBC KHQR field specifications](https://bakong.nbc.gov.kh/download/KHQR/integration/KHQR%20SDK%20Document.pdf)

## Request an ABA PayWay QR

Use `POST /api/v1/payway/generate-qr` with a unique `tran_id` for each test transaction.

```json
{"tran_id":"INV-001","currency":"USD","amount":"1.25","lifetime":15}
```

The server signs the request and calls `/api/payment-gateway/v1/payments/generate-qr` with `abapay_khqr`. Check `status.code` in the gateway response. On success, display the returned `qrImage` or use `qrString` exactly as returned. A successful generation creates a payment request. Payment confirmation is a separate PayWay transaction check. [ABA QR API integration guide](https://developer.payway.com.kh/aba-qr-api/overview)

## Run the offline tests

```powershell
uv run python -m unittest discover -s tests -v
```

The suite uses simulated HTTP responses and an isolated request counter. It checks all ten NBC mappings, token renewal, the PayWay signature, local validation, CRC, and a reference QR matrix.
