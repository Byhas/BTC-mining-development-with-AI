import hashlib
import pytest
from benchmark_sha256d import digest_at, trial


def test_header():
    assert digest_at(0) == hashlib.sha256(hashlib.sha256(bytes(80)).digest()).digest()
    assert digest_at(1) != digest_at(0)


def test_fixed_work():
    rate, digest = trial(5)
    assert rate > 0
    assert digest == digest_at(4).hex()


@pytest.mark.parametrize('count', [0, -1, 2**32 + 1])
def test_invalid_count(count):
    with pytest.raises(ValueError):
        trial(count)
