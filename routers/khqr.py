from fastapi import APIRouter, Response

from schemas.khqr import KHQRRequest
from services.khqr_service import generate_khqr_image

router = APIRouter(prefix="/khqr", tags=["KHQR"])


@router.post(
    "/generate",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
async def generate_khqr_endpoint(request: KHQRRequest):
    image = generate_khqr_image(request.model_dump())
    return Response(content=image, media_type="image/png")
