import unittest

from app.pricing import allocate_discount, refund_for_line


class BalanceTest(unittest.TestCase):
    def test_thirds(self):
        self.assertEqual(sum(allocate_discount([1, 1, 1], 2)), 2)
        self.assertEqual(sum(refund_for_line([333, 333, 334], 100, i) for i in range(3)), 900)
