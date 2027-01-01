def tlv(tag: str, value: str) -> str:
    """Encode a two-digit tag and length for the printable ASCII KHQR fields."""
    if len(tag) != 2 or not tag.isascii() or not tag.isdigit():
        raise ValueError("TLV tag must contain two ASCII digits")
    if not 1 <= len(value) <= 99 or not value.isascii() or not value.isprintable():
        raise ValueError(f"Tag {tag} requires 1 to 99 printable ASCII characters")
    return f"{tag}{len(value):02d}{value}"


def crc(text: str) -> str:
    """CRC-16/CCITT-FALSE over the payload through the final 6304 header."""
    value = 0xFFFF
    for byte in text.encode("ascii"):
        value ^= byte << 8
        for _ in range(8):
            if value & 0x8000:
                value = (value << 1) ^ 0x1021
            else:
                value <<= 1
            value &= 0xFFFF
    return f"{value:04X}"
