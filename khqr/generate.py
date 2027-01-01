import hashlib
import re
import time
from decimal import Decimal
from typing import NamedTuple

from khqr.tlv import crc, tlv

CURRENCY = {"USD": "840", "KHR": "116"}


class GeneratedKHQR(NamedTuple):
    qr: str
    md5: str
    created_at: int
    expires_at: int


def format_amount(amount: Decimal | float, currency: str) -> str:
    value = Decimal(str(amount))
    if currency not in CURRENCY or not value.is_finite() or value <= 0:
        raise ValueError("Provide a positive USD or KHR amount")
    places = 2 if currency == "USD" else 0
    if value.adjusted() >= 13 or value.adjusted() < -places:
        raise ValueError("Amount is outside the KHQR range")
    formatted = f"{value:.{places}f}"
    if Decimal(formatted) != value or len(formatted) > 13:
        raise ValueError("Use whole KHR or USD cents within the 13-character amount field")
    return formatted


def generate(
    account_id: str,
    currency: str,
    amount: Decimal | float,
    bill_number: str,
    expires_at: int | None = None,
    merchant_name: str = "ISTAD Market",
    merchant_city: str = "PHNOM PENH",
    merchant_id: str | None = None,
    acquiring_bank: str | None = None,
) -> GeneratedKHQR:
    """Build a dynamic individual (29) or merchant (30) KHQR."""
    if len(account_id) > 32 or not re.fullmatch(r"[^@\s]+@[^@\s]+", account_id):
        raise ValueError("Use a Bakong account ID of at most 32 characters, e.g. shop@bank")
    if len(bill_number) > 25 or len(merchant_name) > 25 or len(merchant_city) > 15:
        raise ValueError("Bill number and merchant name allow 25 characters, city allows 15")

    account_tag = "29"
    account = tlv("00", account_id)
    if merchant_id is not None or acquiring_bank is not None:
        if not merchant_id or not acquiring_bank or max(len(merchant_id), len(acquiring_bank)) > 32:
            raise ValueError("Supply both merchant ID and acquiring bank, up to 32 characters each")
        account_tag = "30"
        account += tlv("01", merchant_id) + tlv("02", acquiring_bank)

    created_at = time.time_ns() // 1_000_000
    if expires_at is None:
        expires_at = created_at + 15 * 60_000
    if expires_at <= created_at or len(str(expires_at)) != 13:
        raise ValueError("Use a future expiry in Unix milliseconds (13 digits)")

    currency = currency.upper()
    amount_text = format_amount(amount, currency)
    fields = (
        tlv("00", "01"),
        tlv("01", "12"),
        tlv(account_tag, account),
        tlv("52", "5999"),
        tlv("53", CURRENCY[currency]),
        tlv("54", amount_text),
        tlv("58", "KH"),
        tlv("59", merchant_name),
        tlv("60", merchant_city),
        tlv("62", tlv("01", bill_number)),
        tlv("99", tlv("00", str(created_at)) + tlv("01", str(expires_at))),
        "6304",
    )
    body = "".join(fields)
    payload = body + crc(body)
    digest = hashlib.md5(payload.encode("ascii"), usedforsecurity=False).hexdigest()
    return GeneratedKHQR(payload, digest, created_at, expires_at)
