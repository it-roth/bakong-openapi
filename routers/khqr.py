from typing import Literal

from fastapi import APIRouter, HTTPException, Response

from khqr.generate import generate
from khqr.png import render_png
from schemas.khqr import KHQRRequest, KHQRResponse

router = APIRouter(prefix="/khqr", tags=["KHQR"])


@router.post(
    "/generate",
    response_model=KHQRResponse,
    responses={200: {"content": {"image/png": {"schema": {"type": "string", "format": "binary"}}}}},
)
def generate_khqr_endpoint(request: KHQRRequest, format: Literal["png", "json"] = "png"):
    """Generate a local dynamic KHQR. Select JSON to copy the payload into the deeplink API."""
    try:
        result = generate(**request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    if format == "json":
        return KHQRResponse(**result._asdict())
    return Response(
        render_png(result.qr), media_type="image/png", headers={"X-KHQR-MD5": result.md5}
    )
