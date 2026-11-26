import unittest

from pipeline.sync import connect, sync_accounts


class SyncTest(unittest.TestCase):
    def test_new_accounts(self):
        con = connect()
        con.execute("INSERT INTO src_accounts VALUES (1, 'pro', 0, '2026-05-01T10:00:00')")
        sync_accounts(con)
        con.execute("INSERT INTO src_accounts VALUES (2, 'free', 0, '2026-05-01T10:05:00')")
        sync_accounts(con)
        self.assertEqual(con.execute("SELECT id, plan FROM dim_accounts ORDER BY id").fetchall(), [(1, "pro"), (2, "free")])
