import unittest

from pipeline.fx import connect, revenue_usd_cents


class FxTest(unittest.TestCase):
    def test_usd(self):
        con = connect()
        con.execute("INSERT INTO transactions VALUES (1, '2026-01-05', 'USD', 1250)")
        self.assertEqual(revenue_usd_cents(con, "2026-01"), 1250)
