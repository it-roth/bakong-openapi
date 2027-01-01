from fastapi import APIRouter

from schemas.bakong import BakongAPIResponse
from schemas.token import RenewTokenRequest
from services.bakong_client import bakong_client

router = APIRouter(prefix="/token", tags=["Token"])


@router.post("/renew", response_model=BakongAPIResponse)
async def renew_token_endpoint(request: RenewTokenRequest):
    return await bakong_client.renew(request.email)
