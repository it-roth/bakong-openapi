from fastapi import APIRouter

from schemas.account import AccountRequest
from schemas.bakong import BakongAPIResponse
from services.bakong_client import bakong_client

router = APIRouter(prefix="/accounts", tags=["Account"])


@router.post("/check", response_model=BakongAPIResponse)
async def check_account_endpoint(request: AccountRequest):
    return await bakong_client.post("/v1/check_bakong_account", request.model_dump())
