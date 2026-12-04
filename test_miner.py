import unittest

from miner import GENESIS_HEADER, NONCE_SPACE, header_target, search


class Tests(unittest.TestCase):
    def test_genesis(self):
        self.assertEqual(
            search(GENESIS_HEADER, start_nonce=2_083_236_892, limit=2),
            (2_083_236_893, "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f", 2),
        )

    def test_no_solution(self):
        self.assertEqual(search(GENESIS_HEADER, limit=1), (None, None, 1))

    def test_target(self):
        self.assertEqual(header_target(GENESIS_HEADER), 0xffff << 208)
        for bits in (0x01800001, 0x01000001, 0x23000001):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                header_target(GENESIS_HEADER[:72] + bits.to_bytes(4, "little") + b"\0" * 4)

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            search(GENESIS_HEADER[:-1])

    def test_nonce_boundary(self):
        self.assertEqual(search(GENESIS_HEADER, start_nonce=NONCE_SPACE, limit=0), (None, None, 0))
        with self.assertRaises(ValueError):
            search(GENESIS_HEADER, start_nonce=NONCE_SPACE - 1, limit=2)
