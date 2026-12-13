"""Offline fixed-work SHA-256d benchmark; no network or mining rewards.

Run: python benchmark_sha256d.py --count 100000 --repeats 5
Tests: python -m pytest -q test_benchmark_sha256d.py
"""
import argparse
import hashlib
import statistics
import time


def digest_at(nonce: int) -> bytes:
    header = bytes(76) + nonce.to_bytes(4, 'little')
    return hashlib.sha256(hashlib.sha256(header).digest()).digest()


def trial(count: int) -> tuple[float, str]:
    if not 1 <= count <= 2**32:
        raise ValueError('count must be in [1, 2**32]')
    start = time.perf_counter()
    for nonce in range(count):
        digest = digest_at(nonce)
    elapsed = time.perf_counter() - start
    return count / max(elapsed, 1e-12), digest.hex()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1 or not 1 <= args.count <= 2**32:
        parser.error('positive repeats and count in [1, 2**32] required')
    trial(min(args.count, 1000))
    results = [trial(args.count) for _ in range(args.repeats)]
    rates = [rate for rate, _ in results]
    print(f'CPU Python SHA-256d: median {statistics.median(rates):,.0f} hashes/s; range {min(rates):,.0f}–{max(rates):,.0f}')
    print(f'Last digest: {results[-1][1]}')


if __name__ == '__main__':
    main()
