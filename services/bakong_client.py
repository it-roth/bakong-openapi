import asyncio
import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import HTTPException

from core.config import settings


logger = logging.getLogger(__name__)
_USAGE_FILE = Path(__file__).resolve().parents[1] / ".bakong_usage.json"
_USAGE_LOCK = threading.Lock()


def _reserve_daily_request() -> None:
    today = datetime.now(timezone.utc).date().isoformat()
    with _USAGE_LOCK:
        if _USAGE_FILE.exists():
            usage = json.loads(_USAGE_FILE.read_text(encoding="utf-8"))
            if not isinstance(usage, dict):
                raise RuntimeError("Bakong request counter file has an invalid format")
            count = usage.get("count", 0) if usage.get("date") == today else 0
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise RuntimeError("Bakong request counter file has an invalid count")
        else:
            count = 0

        if count >= settings.BAKONG_DAILY_REQUEST_LIMIT:
            raise HTTPException(status_code=429, detail="Bakong daily request limit reached")

        temporary_file = _USAGE_FILE.with_suffix(".json.tmp")
        temporary_file.write_text(
            json.dumps({"date": today, "count": count + 1}),
            encoding="utf-8",
        )
        temporary_file.replace(_USAGE_FILE)


class BakongClient:

    def __init__(self):
        self.base_url = settings.BAKONG_BASE_URL.rstrip("/")
        self.token = settings.BAKONG_TOKEN

    async def post(
        self,
        endpoint: str,
        data: dict | list,
        require_token: bool = True,
        retry_on_401: bool = True,
    ):
        headers = {"Content-Type": "application/json"}
        if require_token:
            if not self.token:
                raise HTTPException(status_code=401, detail="Bakong token is missing")
            headers["Authorization"] = f"Bearer {self.token}"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await self._send(client, endpoint, data, headers)

                if response.status_code == 401 and require_token and retry_on_401:
                    renewed = await self._renew_token(client)
                    if renewed:
                        headers["Authorization"] = f"Bearer {self.token}"
                        response = await self._send(client, endpoint, data, headers)

                return self._handle_response(response)
        except httpx.RequestError as error:
            logger.warning("Bakong transport failed for %s: %s", endpoint, type(error).__name__)
            raise HTTPException(
                status_code=502,
                detail=f"Bakong connection error ({type(error).__name__})",
            ) from error

    async def _send(
        self,
        client: httpx.AsyncClient,
        endpoint: str,
        data: dict | list,
        headers: dict[str, str],
    ) -> httpx.Response:
        await asyncio.to_thread(_reserve_daily_request)
        return await client.post(
            f"{self.base_url}{endpoint}",
            json=data,
            headers=headers,
        )

    async def _renew_token(self, client: httpx.AsyncClient) -> bool:
        if not settings.BAKONG_EMAIL:
            return False

        response = await self._send(
            client,
            "/v1/renew_token",
            {"email": settings.BAKONG_EMAIL},
            {"Content-Type": "application/json"},
        )
        if response.status_code >= 400:
            return False

        try:
            result = self._handle_response(response)
        except HTTPException:
            return False

        data = result.get("data") or {}
        token = data.get("token") or result.get("token")
        if token:
            self.token = token
            return True
        return False

    @staticmethod
    def _handle_response(response: httpx.Response):
        try:
            result = response.json()
        except ValueError:
            result = {"detail": response.text}
            if not response.is_error:
                raise HTTPException(status_code=502, detail="Bakong returned an invalid JSON response")

        if response.is_error:
            raise HTTPException(status_code=response.status_code, detail=result)
        if isinstance(result, dict):
            response_code = result.get("responseCode")
            if response_code is not None and str(response_code) != "0":
                error_code = result.get("errorCode")
                status_code = 503 if str(error_code) == "20" else 502
                raise HTTPException(status_code=status_code, detail=result)
        return result


bakong_client = BakongClient()