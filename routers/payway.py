from fastapi import APIRouter

from schemas.payway import PayWayQRRequest
from services.payway import generate_qr

router = APIRouter(prefix="/payway", tags=["ABA PayWay"])


@router.post("/generate-qr")
async def generate_payway_qr(request: PayWayQRRequest) -> dict:
    """Request an ABA KHQR and return the gateway's QR string, image and status."""
    return await generate_qr(request)
