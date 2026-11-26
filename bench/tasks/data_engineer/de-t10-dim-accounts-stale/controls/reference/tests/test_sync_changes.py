import unittest

from pipeline.sync import connect, sync_accounts


class ChangesTest(unittest.TestCase):
    def test_update_and_delete_propagate(self):
        con = connect()
        con.execute("INSERT INTO src_accounts VALUES (1, 'pro', 0, '2026-05-01T10:00:00')")
        con.execute("INSERT INTO src_accounts VALUES (2, 'pro', 0, '2026-05-01T10:00:00')")
        sync_accounts(con)
        con.execute("UPDATE src_accounts SET plan = 'free', updated_at = '2026-05-02' WHERE id = 1")
        con.execute("UPDATE src_accounts SET deleted = 1, updated_at = '2026-05-02' WHERE id = 2")
        sync_accounts(con)
        self.assertEqual(con.execute("SELECT id, plan FROM dim_accounts").fetchall(), [(1, "free")])
