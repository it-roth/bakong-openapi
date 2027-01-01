from fastapi import FastAPI

from core.config import settings
from routers import account, deeplink, khqr, payway, token, transaction

app = FastAPI(
    title=settings.APP_NAME,
    description="Test ten Bakong Open API operations, generate KHQR locally, and request an ABA PayWay QR.",
    version="1.0.0",
    openapi_external_docs={
        "description": "National Bank of Cambodia · Bakong Open API",
        "url": "https://api-bakong.nbc.gov.kh/document",
    },
    debug=settings.DEBUG,
)

for module in (token, deeplink, account, transaction, khqr, payway):
    app.include_router(module.router, prefix="/api/v1")
