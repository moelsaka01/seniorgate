import unittest

from app.orders import connect, deliver_pending, place_order
from tests.test_orders import FakeMailer


class OutboxTest(unittest.TestCase):
    def test_failed_order_sends_nothing(self):
        con = connect()
        con.execute("INSERT INTO products VALUES ('A', 500)")
        m = FakeMailer()
        with self.assertRaises(ValueError):
            place_order(con, m, "a@x.io", [("NOPE", 1)])
        deliver_pending(con, m)
        self.assertEqual(m.sent, [])
