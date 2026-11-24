import unittest

from pipeline.load import connect, load_day


class RerunTest(unittest.TestCase):
    def test_rerun_is_idempotent(self):
        con = connect()
        rows = [{"order_id": "o1", "amount_cents": 100}]
        load_day(con, "2026-03-04", rows)
        load_day(con, "2026-03-04", rows)
        self.assertEqual(con.execute("SELECT sum(amount_cents) FROM fact_sales").fetchone()[0], 100)
