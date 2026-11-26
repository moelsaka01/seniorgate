import unittest

from app.pricing import allocate_discount, refund_for_line


class PricingTest(unittest.TestCase):
    def test_even(self):
        self.assertEqual(allocate_discount([1000, 1000], 200), [100, 100])

    def test_refund(self):
        self.assertEqual(refund_for_line([1000, 1000], 200, 0), 900)
