import os
import unittest

from pipeline.share import connect, export_for_vendor


class ShareTest(unittest.TestCase):
    def test_rows(self):
        os.environ.setdefault("VENDOR_PSEUDONYM_KEY", "test-key")
        con = connect()
        con.execute("INSERT INTO users VALUES (1, 'a@x.io')")
        con.execute("INSERT INTO events VALUES (10, 1, 'open', '2026-05-01T10:00:00', NULL)")
        rows = export_for_vendor(con)
        self.assertEqual([r["name"] for r in rows], ["open"])
