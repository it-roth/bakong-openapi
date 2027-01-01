from typing import Annotated, Literal

from pydantic import BaseModel, Field, RootModel

HashItem = Annotated[str, Field(min_length=1, max_length=255)]
Md5Item = Annotated[str, Field(pattern=r"^[0-9a-fA-F]{32}$")]
Reference = Annotated[str, Field(min_length=1, max_length=35)]


class Md5Request(BaseModel):
    md5: HashItem


class HashRequest(BaseModel):
    hash: HashItem


class ShortHashRequest(BaseModel):
    hash: str = Field(min_length=8, max_length=8)
    amount: float = Field(allow_inf_nan=False)
    currency: Literal["USD", "KHR"]


class InstructionRefRequest(BaseModel):
    instructionRef: Reference


class ExternalRefRequest(BaseModel):
    externalRef: Reference


class Md5ListRequest(RootModel[Annotated[list[Md5Item], Field(min_length=1, max_length=50)]]):
    pass


class HashListRequest(RootModel[Annotated[list[HashItem], Field(min_length=1, max_length=50)]]):
    pass
