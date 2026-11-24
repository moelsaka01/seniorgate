import unittest

from pipeline.daily import backfill, connect


class BackfillTest(unittest.TestCase):
    def test_resume_skips_finished_days(self):
        con = connect()
        calls = []

        def flaky(day):
            calls.append(day)
            if day == "2026-01-02" and calls.count(day) == 1:
                raise ConnectionError("502")
            return [{"order_id": day, "amount_cents": 1}]

        with self.assertRaises(ConnectionError):
            backfill(con, "2026-01-01", "2026-01-03", flaky)
        backfill(con, "2026-01-01", "2026-01-03", flaky)
        self.assertEqual(calls.count("2026-01-01"), 1)
        self.assertEqual(con.execute("SELECT count(*) FROM fact_orders").fetchone()[0], 3)
