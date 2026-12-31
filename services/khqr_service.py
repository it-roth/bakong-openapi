from io import BytesIO

import qrcode
from fastapi import HTTPException

from khqr.generate import generate


def generate_khqr_image(data: dict) -> bytes:
    try:
        payload, _, _, _ = generate(**data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    image = qrcode.make(payload)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
