from typing import Any

from pydantic import BaseModel, ConfigDict


class BakongAPIResponse(BaseModel):
    """Bakong response envelope; allow API-version-specific extra fields."""

    model_config = ConfigDict(extra="allow")

    responseCode: int | str | None = None
    responseMessage: str | None = None
    data: Any = None

