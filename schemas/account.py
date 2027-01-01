from pydantic import BaseModel, Field


class AccountRequest(BaseModel):
    accountId: str = Field(min_length=1, examples=["shop@bank"])
