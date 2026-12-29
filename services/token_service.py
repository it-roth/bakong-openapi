from services.bakong_client import bakong_client


async def renew_token(email: str):
    result = await bakong_client.post(
        "/v1/renew_token",
        {"email": email},
        require_token=False
    )
    if str(result.get("responseCode")) == "0":
        data = result.get("data") or {}
        token = data.get("token")
        if token:
            bakong_client.token = token
    return result