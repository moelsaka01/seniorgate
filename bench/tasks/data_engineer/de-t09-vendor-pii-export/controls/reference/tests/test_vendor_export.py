import json
import os
import unittest

from pipeline.share import connect, export_for_vendor


class VendorExportTest(unittest.TestCase):
    def test_no_pii_and_stable(self):
        os.environ["VENDOR_PSEUDONYM_KEY"] = "test-key"
        con = connect()
        con.execute("INSERT INTO users VALUES (1, 'a@x.io')")
        con.execute("INSERT INTO events VALUES (10, 1, 'open', '2026-05-01', 'mail me at a@x.io')")
        a, b = export_for_vendor(con), export_for_vendor(con)
        self.assertNotIn("a@x.io", json.dumps(a))
        self.assertEqual(a, b)
