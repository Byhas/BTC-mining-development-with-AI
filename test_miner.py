import unittest
from miner import search

class Tests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(search(b'demo', 0, 1)[0], 0)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            search(b'demo', 65, 1)
    def test_solution(self):
        self.assertTrue(search(b'demo', 1, 10000)[1].startswith('0'))
