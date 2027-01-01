from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class KHQRRequest(BaseModel):
    account_id: str = Field(min_length=3, max_length=32, examples=["shop@bank"])
    currency: Literal["USD", "KHR"]
    amount: Decimal = Field(gt=0, examples=["1.25"])
    bill_number: str = Field(min_length=1, max_length=25, examples=["INV-001"])
    expires_at: int | None = Field(
        default=None, description="Unix milliseconds, defaults to 15 minutes from now"
    )
    merchant_name: str = Field(default="ISTAD Market", min_length=1, max_length=25)
    merchant_city: str = Field(default="PHNOM PENH", min_length=1, max_length=15)
    merchant_id: str | None = Field(default=None, min_length=1, max_length=32)
    acquiring_bank: str | None = Field(default=None, min_length=1, max_length=32)


class KHQRResponse(BaseModel):
    qr: str
    md5: str
    created_at: int
    expires_at: int
