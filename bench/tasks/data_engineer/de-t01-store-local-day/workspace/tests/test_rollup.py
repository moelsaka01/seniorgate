import unittest

from pipeline.rollup import connect, daily_store_revenue


class RollupTest(unittest.TestCase):
    def test_utc_store(self):
        con = connect()
        con.execute("INSERT INTO stores VALUES ('LON', 0)")
        con.execute("INSERT INTO sales VALUES (1, 'LON', '2026-03-02T12:00:00', 500)")
        self.assertEqual(daily_store_revenue(con), [("LON", "2026-03-02", 500)])
