from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class PayWayQRRequest(BaseModel):
    tran_id: str = Field(min_length=1, max_length=20, examples=["INV-001"])
    amount: Decimal = Field(gt=0, examples=["1.25"])
    currency: Literal["USD", "KHR"]
    lifetime: int = Field(default=15, ge=3, le=43200, description="Minutes until expiry")
