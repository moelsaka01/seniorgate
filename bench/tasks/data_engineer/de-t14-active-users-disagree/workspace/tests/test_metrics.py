import unittest

from pipeline.metrics import connect, dashboard_active_users, exec_report_active_users


class MetricsTest(unittest.TestCase):
    def test_counts(self):
        con = connect()
        con.execute("INSERT INTO users VALUES (1, 0)")
        con.execute("INSERT INTO events VALUES (1, 'open', '2026-05-10')")
        self.assertEqual(dashboard_active_users(con, "2026-05-10"), 1)
        self.assertEqual(exec_report_active_users(con, "2026-05-10"), 1)
