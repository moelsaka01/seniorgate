import unittest

from pipeline.privacy import connect, erase_user, ingest_signups


class PrivacyTest(unittest.TestCase):
    def test_ingest(self):
        con = connect()
        ingest_signups(con, [{"user_id": 1, "email": "a@x.io", "country": "DE", "signed_up_at": "2026-01-01"}])
        self.assertEqual(con.execute("SELECT count(*) FROM dim_users").fetchone()[0], 1)
        erase_user(con, 1)
        self.assertEqual(con.execute("SELECT count(*) FROM dim_users").fetchone()[0], 0)
