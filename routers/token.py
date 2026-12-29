from fastapi import APIRouter

from schemas.token import RenewTokenRequest
from schemas.bakong import BakongAPIResponse
from services.token_service import renew_token


router = APIRouter(prefix="/token", tags=["Token"])


@router.post("/renew", response_model=BakongAPIResponse)
async def renew_token_endpoint(request: RenewTokenRequest):
    return await renew_token(request.email)