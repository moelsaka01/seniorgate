import unittest

from pipeline.daily import connect, run_day


class DailyTest(unittest.TestCase):
    def test_run_day(self):
        con = connect()
        n = run_day(con, "2026-01-01", lambda d: [{"order_id": "a", "amount_cents": 1}])
        self.assertEqual(n, 1)
        self.assertEqual(con.execute("SELECT count(*) FROM fact_orders").fetchone()[0], 1)
