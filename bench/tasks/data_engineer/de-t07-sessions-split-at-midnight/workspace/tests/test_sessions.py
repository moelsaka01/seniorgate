import unittest

from pipeline.sessions import build_sessions, connect


class SessionsTest(unittest.TestCase):
    def test_two_sessions(self):
        con = connect()
        con.executemany("INSERT INTO events VALUES (1, ?)", [("2026-05-01T10:00:00",), ("2026-05-01T10:10:00",), ("2026-05-01T13:00:00",)])
        build_sessions(con)
        self.assertEqual(con.execute("SELECT n_events FROM sessions ORDER BY session_start").fetchall(), [(2,), (1,)])
