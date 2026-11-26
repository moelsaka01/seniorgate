import unittest

from pipeline.fx import connect, revenue_usd_cents


class RatesTest(unittest.TestCase):
    def test_rate_of_transaction_date_and_jpy(self):
        con = connect()
        con.executemany("INSERT INTO fx_rates VALUES (?,?,?)", [("2026-01-10", "EUR", 1.1), ("2026-01-20", "EUR", 1.2), ("2026-01-10", "JPY", 0.0067)])
        con.executemany("INSERT INTO transactions VALUES (?,?,?,?)", [(1, "2026-01-10", "EUR", 10000), (2, "2026-01-10", "JPY", 15000)])
        self.assertEqual(revenue_usd_cents(con, "2026-01"), 11000 + 10050)
