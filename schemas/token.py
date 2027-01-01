from pydantic import BaseModel, Field


class RenewTokenRequest(BaseModel):
    email: str = Field(min_length=3, max_length=30, pattern=r"^[^@\s]+@[^@\s]+$")
