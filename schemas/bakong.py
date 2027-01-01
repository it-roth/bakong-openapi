from typing import Any

from pydantic import BaseModel, ConfigDict


class BakongAPIResponse(BaseModel):
    """NBC response fields and operation-specific data."""

    model_config = ConfigDict(extra="allow")

    responseCode: int | str | None = None
    responseMessage: str | None = None
    errorCode: int | str | None = None
    data: Any = None
