import unittest

from pipeline.rollup import connect, daily_store_revenue, weekly_store_revenue


class LocalDayTest(unittest.TestCase):
    def test_tokyo_after_midnight(self):
        con = connect()
        con.execute("INSERT INTO stores VALUES ('TYO', 540)")
        con.execute("INSERT INTO sales VALUES (1, 'TYO', '2026-03-01T16:30:00', 100)")
        self.assertEqual(daily_store_revenue(con), [("TYO", "2026-03-02", 100)])
        self.assertEqual(weekly_store_revenue(con), [("TYO", "2026-03-02", 100)])
