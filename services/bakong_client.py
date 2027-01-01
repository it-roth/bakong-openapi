import asyncio
import json
import threading
from datetime import UTC, datetime
from pathlib import Path

import httpx
from fastapi import HTTPException

from core.config import settings
from services.provider import read_json

_USAGE_FILE = Path(__file__).resolve().parents[1] / ".bakong_usage.json"
_USAGE_LOCK = threading.Lock()


def _reserve_daily_request() -> None:
    today = datetime.now(UTC).date().isoformat()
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
        self._renew_lock = asyncio.Lock()

    async def _send(
        self,
        client: httpx.AsyncClient,
        endpoint: str,
        data: dict | list,
        token: str | None = None,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        await asyncio.to_thread(_reserve_daily_request)
        return await client.post(endpoint, json=data, headers=headers)

    async def _renew(self, client: httpx.AsyncClient, email: str) -> dict:
        response = await self._send(client, "/v1/renew_token", {"email": email})
        result = read_json(response, "Bakong")
        if str(result.get("responseCode")) == "0":
            data = result.get("data")
            token = data.get("token") if isinstance(data, dict) else None
            if not isinstance(token, str) or not token:
                raise HTTPException(
                    status_code=502, detail="Bakong renewal response is missing a token"
                )
            self.token = token
        return result

    async def renew(self, email: str) -> dict:
        try:
            async with (
                self._renew_lock,
                httpx.AsyncClient(base_url=self.base_url, timeout=30) as client,
            ):
                return await self._renew(client, email)
        except httpx.RequestError as error:
            raise HTTPException(status_code=502, detail="Could not reach Bakong") from error

    async def post(self, endpoint: str, data: dict | list, require_token: bool = True) -> dict:
        token = self.token if require_token else None
        if require_token and not token:
            raise HTTPException(status_code=401, detail="Bakong token is missing")

        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=30) as client:
                response = await self._send(client, endpoint, data, token)
                if response.status_code == 401 and require_token and settings.BAKONG_EMAIL:
                    async with self._renew_lock:
                        renewed = self.token != token
                        if not renewed:
                            renewal = await self._renew(client, settings.BAKONG_EMAIL)
                            renewed = str(renewal.get("responseCode")) == "0"
                    if renewed:
                        response = await self._send(client, endpoint, data, self.token)
                return read_json(response, "Bakong")
        except httpx.RequestError as error:
            raise HTTPException(status_code=502, detail="Could not reach Bakong") from error


bakong_client = BakongClient()
