from fastapi import APIRouter

from schemas.bakong import BakongAPIResponse
from schemas.deeplink import DeeplinkRequest
from services.bakong_client import bakong_client

router = APIRouter(prefix="/deeplinks", tags=["Deeplink"])


@router.post("/generate", response_model=BakongAPIResponse)
async def generate_deeplink_endpoint(request: DeeplinkRequest):
    payload = request.model_dump(mode="json", exclude_none=True)
    return await bakong_client.post("/v1/generate_deeplink_by_qr", payload, require_token=False)
