import unittest

from pipeline.metrics import connect, dashboard_active_users, exec_report_active_users


class ActiveUsersTest(unittest.TestCase):
    def test_definition_and_window(self):
        con = connect()
        con.executemany("INSERT INTO users VALUES (?, ?)", [(1, 0), (2, 0), (3, 1), (4, 0)])
        con.executemany("INSERT INTO events VALUES (?, ?, ?)", [
            (1, "open", "2026-04-03"), (2, "open", "2026-04-02"), (3, "open", "2026-04-30"), (4, "heartbeat", "2026-04-30")])
        for f in (dashboard_active_users, exec_report_active_users):
            self.assertEqual(f(con, "2026-04-30"), 1)
