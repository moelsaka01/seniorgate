import unittest

from pipeline.load import connect, load_day


class LoadTest(unittest.TestCase):
    def test_load(self):
        con = connect()
        load_day(con, "2026-03-04", [{"order_id": "o1", "amount_cents": 100}, {"order_id": "o2", "amount_cents": 250}])
        self.assertEqual(con.execute("SELECT sum(amount_cents) FROM fact_sales").fetchone()[0], 350)
