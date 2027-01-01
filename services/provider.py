import httpx
from fastapi import HTTPException


def read_json(response: httpx.Response, provider: str) -> dict:
    """Keep provider business results intact and surface HTTP or protocol errors."""
    try:
        result = response.json()
    except ValueError:
        result = None
    if not response.is_success:
        status = response.status_code if response.is_error else 502
        raise HTTPException(
            status_code=status, detail=result or f"Unexpected HTTP response from {provider}"
        )
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail=f"{provider} returned an invalid JSON object")
    return result
