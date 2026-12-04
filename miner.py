import hashlib
import time


GENESIS_HEADER = bytes.fromhex(
    "01000000" + "00" * 32
    + "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    + "29ab5f49ffff001d1dac2b7c"
)
NONCE_SPACE = 1 << 32


def sha256d(data):
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def header_target(header):
    if len(header) != 80:
        raise ValueError("Bitcoin headers must be 80 bytes")
    bits = int.from_bytes(header[72:76], "little")
    exponent = bits >> 24
    coefficient = bits & 0x7fffff
    if exponent <= 3:
        target = coefficient >> (8 * (3 - exponent))
    else:
        target = coefficient << (8 * (exponent - 3))
    if bits & 0x800000 or not 0 < target < (1 << 256):
        raise ValueError("invalid compact proof-of-work target")
    return target


def search(header, *, start_nonce=0, limit=1_000_000):
    """Return (nonce, displayed block hash, attempts), scanning ascending nonces."""
    target = header_target(header)
    if not 0 <= start_nonce <= NONCE_SPACE or not 0 <= limit <= NONCE_SPACE - start_nonce:
        raise ValueError("nonce range must fit within the 32-bit nonce space")
    prefix = header[:76]
    for offset in range(limit):
        nonce = start_nonce + offset
        digest = sha256d(prefix + nonce.to_bytes(4, "little"))
        if int.from_bytes(digest, "little") <= target:
            return nonce, digest[::-1].hex(), offset + 1
    return None, None, limit


if __name__ == "__main__":
    known_nonce = int.from_bytes(GENESIS_HEADER[76:], "little")
    start = time.perf_counter()
    result = search(GENESIS_HEADER, start_nonce=known_nonce - 100_000, limit=100_001)
    print(result, "CPU hashes/s:", result[2] / (time.perf_counter() - start))
