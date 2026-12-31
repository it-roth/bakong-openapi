from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class KHQRRequest(BaseModel):
    account_id: str = Field(min_length=1, max_length=99)
    currency: Literal["USD", "KHR"]
    amount: Decimal = Field(gt=0)
    bill_number: str = Field(min_length=1, max_length=25)
    expires_at: int | None = None
    merchant_name: str = Field(default="ISTAD Market", min_length=1, max_length=99)

    @field_validator("account_id", "merchant_name")
    @classmethod
    def require_ascii(cls, value: str) -> str:
        if not value.isascii():
            raise ValueError("KHQR values must use ASCII characters")
        return value
