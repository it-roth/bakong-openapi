from fastapi import FastAPI

from core.config import settings
from routers import account, deeplink, khqr, token, transaction


app = FastAPI(
    title=settings.APP_NAME,
    description="Local test client for the Bakong Open API",
    version="1.0.0",
    debug=settings.DEBUG,
)

app.include_router(token.router, prefix="/api/v1")
app.include_router(deeplink.router, prefix="/api/v1")
app.include_router(khqr.router, prefix="/api/v1")
app.include_router(account.router, prefix="/api/v1")
app.include_router(transaction.router, prefix="/api/v1")