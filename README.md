# Bakong Open API Test Client

## Project purpose

A small FastAPI test client for calling the ten Bakong Open API operations listed below. Use it to manually try Bakong requests and inspect their responses in Swagger. It sends requests with async `httpx`, a Bearer token, and a 30-second timeout. If Bakong returns `401`, it renews the token and retries the original request once.

This is an API testing tool, not a payment system: it can generate a local KHQR image for scanning, but it does not persist payments or handle orders. The deeplink endpoint forwards a QR value that you provide. There is no database, SQLAlchemy, Stripe, or storefront.

## Clone and set up

Prerequisites: Python 3.12 or newer, `uv`, and Bakong API credentials you are authorized to use.

1. Clone the repository and enter its folder:

   ```powershell
   git clone <repository-url>
   Set-Location bakong-demo
   ```

2. Install the project dependencies:

   ```powershell
   uv sync
   ```

3. Create `.env` from the example and add your Bakong credentials:

   ```powershell
   Copy-Item .env.example .env
   ```

   Set `BAKONG_TOKEN` and `BAKONG_EMAIL` in `.env`. Keep this file private; do not commit it.

4. Start the API locally:

   ```powershell
   uv run uvicorn main:app --reload --host 127.0.0.1
   ```

5. Open `http://127.0.0.1:8000/docs` and use **Try it out** to call the endpoints.

## Request limit

The client caps requests at 100 per UTC day (or the lower value configured by `BAKONG_DAILY_REQUEST_LIMIT`). Requests used for token renewal and retry count toward the limit. The counter is saved locally in `.bakong_usage.json`, so it survives restarts. Run one Uvicorn process; multiple workers would each have their own in-process lock and could exceed the limit.

## Ten Bakong API calls

| Bakong Open API | Local test endpoint |
| --- | --- |
| Renew token | `POST /api/v1/token/renew` |
| Generate deeplink by QR | `POST /api/v1/deeplinks/generate` |
| Generate local KHQR PNG | `POST /api/v1/khqr/generate` |
| Check Bakong account | `POST /api/v1/accounts/check` |
| Check transaction by MD5 | `POST /api/v1/transactions/md5` |
| Check transaction by hash | `POST /api/v1/transactions/hash` |
| Check transaction by short hash | `POST /api/v1/transactions/short-hash` |
| Check transaction by instruction reference | `POST /api/v1/transactions/instruction-ref` |
| Check transaction by external reference | `POST /api/v1/transactions/external-ref` |
| Check transactions by MD5 list | `POST /api/v1/transactions/md5-list` |
| Check transactions by hash list | `POST /api/v1/transactions/hash-list` |

Use the request schemas shown in Swagger at `/docs`. The MD5-list endpoint accepts up to 50 hashes per request. Keep the app bound to localhost while testing and use only credentials you are authorized to use.

To scan a locally generated KHQR, call `POST /api/v1/khqr/generate` with `account_id`, `currency` (`USD` or `KHR`), `amount`, and `bill_number` (1-25 characters). The response is a PNG image; open it on a screen and scan it with a KHQR-compatible banking app. Local generation and QR readability do not guarantee that the merchant account or payment will be accepted by ABA or another bank.
