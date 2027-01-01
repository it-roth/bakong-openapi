from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Bakong Integration API"
    BAKONG_BASE_URL: str = "https://sit-api-bakong.nbc.gov.kh"
    BAKONG_TOKEN: str = ""
    BAKONG_EMAIL: str = ""
    BAKONG_DAILY_REQUEST_LIMIT: int = Field(default=100, gt=0, le=100)
    PAYWAY_BASE_URL: str = "https://checkout-sandbox.payway.com.kh"
    PAYWAY_MERCHANT_ID: str = ""
    PAYWAY_API_KEY: SecretStr = SecretStr("")
    DEBUG: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
