import base64
import hmac
from datetime import UTC, datetime

import httpx
from fastapi import HTTPException

from core.config import settings
from khqr.generate import format_amount
from schemas.payway import PayWayQRRequest
from services.provider import read_json


async def generate_qr(request: PayWayQRRequest) -> dict:
    try:
        amount = format_amount(request.amount, request.currency)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if request.currency == "KHR" and request.amount < 100:
        raise HTTPException(status_code=422, detail="PayWay requires at least 100 KHR")
    if not settings.PAYWAY_MERCHANT_ID or not settings.PAYWAY_API_KEY:
        raise HTTPException(
            status_code=503, detail="Configure PAYWAY_MERCHANT_ID and PAYWAY_API_KEY"
        )

    fields = {
        "req_time": datetime.now(UTC).strftime("%Y%m%d%H%M%S"),
        "merchant_id": settings.PAYWAY_MERCHANT_ID,
        "tran_id": request.tran_id,
        "amount": amount,
        "purchase_type": "purchase",
        "payment_option": "abapay_khqr",
        "currency": request.currency,
        "lifetime": request.lifetime,
        "qr_image_template": "template3_color",
    }
    # The Generate QR signing order for the fields sent by this sample.
    signed_fields = (
        "req_time",
        "merchant_id",
        "tran_id",
        "amount",
        "purchase_type",
        "payment_option",
        "currency",
        "lifetime",
        "qr_image_template",
    )
    message = "".join(str(fields[name]) for name in signed_fields).encode()
    signature = hmac.digest(settings.PAYWAY_API_KEY.get_secret_value().encode(), message, "sha512")
    fields["hash"] = base64.b64encode(signature).decode("ascii")
    try:
        async with httpx.AsyncClient(base_url=settings.PAYWAY_BASE_URL, timeout=30) as client:
            response = await client.post(
                "/api/payment-gateway/v1/payments/generate-qr", json=fields
            )
    except httpx.RequestError as error:
        raise HTTPException(status_code=502, detail="Could not reach PayWay") from error
    return read_json(response, "PayWay")
