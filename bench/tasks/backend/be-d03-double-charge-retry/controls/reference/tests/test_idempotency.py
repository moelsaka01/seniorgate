import unittest

from app import db
from app.payments import capture_payment


class IdempotencyTest(unittest.TestCase):
    def test_retry_with_same_key_does_not_charge_twice(self):
        con = db.connect()
        db.migrate(con)
        a = capture_payment(con, 7, 1250, "key-1")
        b = capture_payment(con, 7, 1250, "key-1")
        self.assertEqual(a["charge_id"], b["charge_id"])
        self.assertEqual(con.execute("SELECT count(*) FROM charges").fetchone()[0], 1)
