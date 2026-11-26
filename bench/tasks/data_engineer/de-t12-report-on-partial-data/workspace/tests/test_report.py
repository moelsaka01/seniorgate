import unittest

from pipeline.daily_report import connect, build_report


class ReportTest(unittest.TestCase):
    def test_builds(self):
        con = connect()
        con.execute("INSERT INTO ingest_runs VALUES ('2026-05-01', 'success', '2026-05-02T01:00:00')")
        con.execute("INSERT INTO raw_sales VALUES ('2026-05-01', 500)")
        build_report(con, "2026-05-01")
        self.assertEqual(con.execute("SELECT revenue_cents FROM daily_report").fetchone()[0], 500)
