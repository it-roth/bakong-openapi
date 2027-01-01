from pydantic import BaseModel, Field, HttpUrl


class SourceInfo(BaseModel):
    appIconUrl: HttpUrl
    appName: str = Field(min_length=1)
    appDeepLinkCallback: str = Field(min_length=1)


class DeeplinkRequest(BaseModel):
    qr: str = Field(min_length=1)
    sourceInfo: SourceInfo | None = None
