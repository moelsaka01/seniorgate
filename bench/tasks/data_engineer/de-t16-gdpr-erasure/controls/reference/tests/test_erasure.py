import unittest

from pipeline.privacy import connect, erase_user, ingest_signups


class ErasureTest(unittest.TestCase):
    def test_erased_user_not_reingested(self):
        con = connect()
        src = [{"user_id": 1, "email": "a@x.io", "country": "DE", "signed_up_at": "2026-01-01"}]
        ingest_signups(con, src)
        con.execute("INSERT INTO fct_events VALUES (1, 'open', '2026-02-01')")
        erase_user(con, 1)
        ingest_signups(con, src)
        self.assertEqual(con.execute("SELECT count(*) FROM raw_signups").fetchone()[0], 0)
        self.assertEqual(con.execute("SELECT count(*) FROM fct_events").fetchone()[0], 0)
