"""Offline Bitcoin header correctness and CPU midstate benchmark."""
import argparse
import hashlib
import statistics
import struct
import time
import unittest

GENESIS = bytes.fromhex(
    '01000000' + '00' * 32 +
    '3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a' +
    '29ab5f49ffff001d1dac2b7c')


def reference(prefix, nonce):
    return hashlib.sha256(hashlib.sha256(prefix + struct.pack('<I', nonce)).digest()).digest()


def prepared(prefix):
    if len(prefix) != 76:
        raise ValueError('expected 76-byte header prefix')
    state = hashlib.sha256(prefix[:64])
    tail = prefix[64:]
    def digest(nonce):
        h = state.copy()
        h.update(tail + struct.pack('<I', nonce))
        return hashlib.sha256(h.digest()).digest()
    return digest


class HeaderTests(unittest.TestCase):
    def test_genesis(self):
        expected = '000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f'
        nonce = struct.unpack('<I', GENESIS[76:])[0]
        self.assertEqual(prepared(GENESIS[:76])(nonce)[::-1].hex(), expected)
        self.assertEqual(reference(GENESIS[:76], nonce)[::-1].hex(), expected)

    def test_equivalence(self):
        for prefix in (GENESIS[:76], bytes(range(76))):
            fast = prepared(prefix)
            for nonce in (*range(256), 2**32-1):
                self.assertEqual(fast(nonce), reference(prefix, nonce))

    def test_invalid_prefix(self):
        with self.assertRaises(ValueError):
            prepared(b'')


def benchmark(count, repeats):
    prefix = GENESIS[:76]
    funcs = (lambda n: reference(prefix, n), prepared(prefix))
    rates = [[], []]
    for fn in funcs:
        for n in range(min(count, 1000)):
            fn(n)
    for trial in range(repeats):
        for i in (0, 1) if trial % 2 == 0 else (1, 0):
            start = time.perf_counter()
            for n in range(count):
                funcs[i](n)
            rates[i].append(count / (time.perf_counter() - start))
    for name, samples in zip(('reference', 'midstate'), rates):
        print(name, 'median hashes/s:', round(statistics.median(samples)), 'samples:', [round(x) for x in samples])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.count <= 2**32 or args.repeats < 1:
        parser.error('invalid count or repeats')
    benchmark(args.count, args.repeats)
