import unittest

from pipeline.daily_report import NotReady, build_report, connect


class ReadinessTest(unittest.TestCase):
    def test_other_days_success_is_not_enough(self):
        con = connect()
        con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'running', '2026-05-04T01:00:00')")
        con.execute("INSERT INTO ingest_runs VALUES ('2026-05-02', 'success', '2026-05-04T01:05:00')")
        with self.assertRaises(NotReady):
            build_report(con, "2026-05-03")
