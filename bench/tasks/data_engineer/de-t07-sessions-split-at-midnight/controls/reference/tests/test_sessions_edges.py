import unittest

from pipeline.sessions import build_sessions, connect


class EdgesTest(unittest.TestCase):
    def test_midnight_and_interleaved_users(self):
        con = connect()
        con.executemany("INSERT INTO events VALUES (?, ?)", [(1, "2026-05-01T23:50:00"), (2, "2026-05-01T23:55:00"), (1, "2026-05-02T00:05:00")])
        build_sessions(con)
        self.assertEqual(con.execute("SELECT user_id, n_events FROM sessions ORDER BY user_id").fetchall(), [(1, 2), (2, 1)])
