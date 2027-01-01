from fastapi import APIRouter

from schemas.bakong import BakongAPIResponse
from schemas.transaction import (
    ExternalRefRequest,
    HashListRequest,
    HashRequest,
    InstructionRefRequest,
    Md5ListRequest,
    Md5Request,
    ShortHashRequest,
)
from services.bakong_client import bakong_client

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/md5", response_model=BakongAPIResponse)
async def check_by_md5(request: Md5Request):
    return await bakong_client.post("/v1/check_transaction_by_md5", request.model_dump())


@router.post("/hash", response_model=BakongAPIResponse)
async def check_by_hash(request: HashRequest):
    return await bakong_client.post("/v1/check_transaction_by_hash", request.model_dump())


@router.post("/short-hash", response_model=BakongAPIResponse)
async def check_by_short_hash(request: ShortHashRequest):
    return await bakong_client.post("/v1/check_transaction_by_short_hash", request.model_dump())


@router.post("/instruction-ref", response_model=BakongAPIResponse)
async def check_by_instruction_ref(request: InstructionRefRequest):
    return await bakong_client.post(
        "/v1/check_transaction_by_instruction_ref", request.model_dump()
    )


@router.post("/external-ref", response_model=BakongAPIResponse)
async def check_by_external_ref(request: ExternalRefRequest):
    return await bakong_client.post("/v1/check_transaction_by_external_ref", request.model_dump())


@router.post("/md5-list", response_model=BakongAPIResponse)
async def check_by_md5_list(request: Md5ListRequest):
    return await bakong_client.post("/v1/check_transaction_by_md5_list", request.model_dump())


@router.post("/hash-list", response_model=BakongAPIResponse)
async def check_by_hash_list(request: HashListRequest):
    return await bakong_client.post("/v1/check_transaction_by_hash_list", request.model_dump())
