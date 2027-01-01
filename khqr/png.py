"""Byte-mode QR version 11-L for the bounded KHQR payload (up to 321 bytes).

This version has four equal Reed-Solomon blocks of 81 data and 20 parity
bytes. PNG uses 8-bit grayscale, six pixels per module and a four-module margin.
"""

import struct
import zlib
from itertools import cycle, groupby, islice, pairwise

SIZE = 61
BLOCK_SIZE = 81
PARITY_SIZE = 20
DATA_SIZE = 4 * BLOCK_SIZE


def _multiply(left: int, right: int) -> int:
    """Multiply two QR error-correction coefficients in GF(256)."""
    result = 0
    while right:
        if right & 1:
            result ^= left
        right >>= 1
        left <<= 1
        if left & 0x100:
            left ^= 0x11D
    return result


def _codewords(payload: bytes) -> bytes:
    # Four mode bits, 16 length bits, payload, four terminator bits.
    if len(payload) > DATA_SIZE - 3:
        raise ValueError("QR payload exceeds version 11-L capacity")
    bits = f"0100{len(payload):016b}" + "".join(f"{byte:08b}" for byte in payload) + "0000"
    data = bytearray(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))
    data.extend(islice(cycle((0xEC, 0x11)), DATA_SIZE - len(data)))

    generator = [1]
    root = 1
    for _ in range(PARITY_SIZE):
        product = [0] * (len(generator) + 1)
        for i, coefficient in enumerate(generator):
            product[i] ^= coefficient
            product[i + 1] ^= _multiply(coefficient, root)
        generator = product
        root = _multiply(root, 2)

    blocks = []
    for start in range(0, DATA_SIZE, BLOCK_SIZE):
        block = data[start : start + BLOCK_SIZE]
        remainder = block + bytearray(PARITY_SIZE)
        for i in range(BLOCK_SIZE):
            factor = remainder[i]
            for j, coefficient in enumerate(generator):
                remainder[i + j] ^= _multiply(factor, coefficient)
        blocks.append(block + remainder[BLOCK_SIZE:])
    return bytes(byte for column in zip(*blocks) for byte in column)


def _bch(data: int, polynomial: int) -> int:
    shift = polynomial.bit_length() - 1
    message = data << shift
    remainder = message
    while remainder.bit_length() > shift:
        remainder ^= polynomial << (remainder.bit_length() - polynomial.bit_length())
    return message | remainder


def _patterns(mask: int) -> list[list[int | None]]:
    matrix = [[None] * SIZE for _ in range(SIZE)]
    for i in range(SIZE):
        matrix[6][i] = matrix[i][6] = int(i % 2 == 0)

    def square(x: int, y: int, radius: int, white_rings: tuple[int, ...]):
        for row in range(max(0, y - radius), min(SIZE, y + radius + 1)):
            for col in range(max(0, x - radius), min(SIZE, x + radius + 1)):
                ring = max(abs(row - y), abs(col - x))
                matrix[row][col] = int(ring not in white_rings)

    for x, y in ((3, 3), (SIZE - 4, 3), (3, SIZE - 4)):
        square(x, y, 4, (2, 4))
    for x in (6, 30, 54):
        for y in (6, 30, 54):
            if (x, y) not in ((6, 6), (6, 54), (54, 6)):
                square(x, y, 2, (1,))

    version_bits = _bch(11, 0x1F25)
    for i in range(18):
        x, y = SIZE - 11 + i % 3, i // 3
        matrix[y][x] = matrix[x][y] = (version_bits >> i) & 1

    format_bits = _bch(8 | mask, 0x537) ^ 0x5412  # Level L is 01.
    first = [(8, y) for y in (0, 1, 2, 3, 4, 5, 7, 8)]
    first += [(x, 8) for x in (7, 5, 4, 3, 2, 1, 0)]
    second = [(SIZE - 1 - i, 8) for i in range(8)]
    second += [(8, y) for y in range(SIZE - 7, SIZE)]
    for i, ((x, y), (u, v)) in enumerate(zip(first, second)):
        matrix[y][x] = matrix[v][u] = (format_bits >> i) & 1
    matrix[SIZE - 8][8] = 1
    return matrix


# A zero mask expression inverts the corresponding data module.
_MASKS = (
    lambda x, y: (x + y) % 2,
    lambda x, y: y % 2,
    lambda x, y: x % 3,
    lambda x, y: (x + y) % 3,
    lambda x, y: (y // 2 + x // 3) % 2,
    lambda x, y: x * y % 2 + x * y % 3,
    lambda x, y: (x * y % 2 + x * y % 3) % 2,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2,
)


def _matrix(words: bytes, mask: int) -> list[bytes]:
    matrix = _patterns(mask)
    bits = iter((word >> shift) & 1 for word in words for shift in range(7, -1, -1))
    upward = True
    for right in range(SIZE - 1, 0, -2):
        if right <= 6:
            right -= 1  # Skip the vertical timing pattern.
        for y in reversed(range(SIZE)) if upward else range(SIZE):
            for x in (right, right - 1):
                if matrix[y][x] is None:
                    matrix[y][x] = next(bits) ^ (_MASKS[mask](x, y) == 0)
        upward = not upward
    return [bytes(row) for row in matrix]


def _penalty(rows: list[bytes]) -> int:
    score = 0
    for line in [*rows, *map(bytes, zip(*rows))]:
        for _, run in groupby(line):
            length = sum(1 for _ in run)
            if length >= 5:
                score += length - 2
        for sequence in (b"\0\0\0\0\1\0\1\1\1\0\1", b"\1\0\1\1\1\0\1\0\0\0\0"):
            score += 40 * line.count(sequence)
    for upper, lower in pairwise(rows):
        score += 3 * sum(a == b == c == d for a, b, c, d in zip(upper, upper[1:], lower, lower[1:]))
    dark = sum(map(sum, rows))
    return score + 10 * (abs(20 * dark - 10 * SIZE**2) // SIZE**2)


def render_png(payload: str) -> bytes:
    words = _codewords(payload.encode("ascii"))
    rows = min((_matrix(words, mask) for mask in range(8)), key=_penalty)
    scale, border = 6, 4
    width = (SIZE + 2 * border) * scale
    margin = b"\xff" * (border * scale)
    quiet = (b"\0" + b"\xff" * width) * (border * scale)
    pixels = bytearray(quiet)
    for row in rows:
        modules = b"".join((b"\0" if dark else b"\xff") * scale for dark in row)
        pixels.extend((b"\0" + margin + modules + margin) * scale)
    pixels.extend(quiet)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">IIBBBBB", width, width, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )
