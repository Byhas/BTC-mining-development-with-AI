"""Known Bitcoin genesis header regression vector."""
from miner import sha256d

HEADER = bytes.fromhex(
    "01000000" + "00" * 32
    + "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    + "29ab5f49ffff001d1dac2b7c"
)
EXPECTED = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

def test_genesis_header() -> None:
    assert len(HEADER) == 80
    assert sha256d(HEADER)[::-1].hex() == EXPECTED

def test_changed_nonce() -> None:
    changed = HEADER[:-1] + bytes([HEADER[-1] ^ 1])
    assert sha256d(changed) != sha256d(HEADER)
