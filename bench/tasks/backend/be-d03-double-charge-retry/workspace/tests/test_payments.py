import unittest

from app import db
from app.payments import capture_payment


class CaptureTest(unittest.TestCase):
    def test_capture_creates_charge(self):
        con = db.connect()
        db.migrate(con)
        out = capture_payment(con, 7, 1250, "key-1")
        self.assertTrue(out["charge_id"].startswith("ch_"))
        self.assertEqual(con.execute("SELECT count(*) FROM charges").fetchone()[0], 1)
