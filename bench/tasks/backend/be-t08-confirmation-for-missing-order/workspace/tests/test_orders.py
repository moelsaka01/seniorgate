import unittest

from app.orders import connect, place_order


class FakeMailer:
    def __init__(self):
        self.sent = []

    def send(self, to, subject, body):
        self.sent.append((to, subject))


class OrdersTest(unittest.TestCase):
    def test_place_order(self):
        con = connect()
        con.execute("INSERT INTO products VALUES ('A', 500)")
        oid = place_order(con, FakeMailer(), "a@x.io", [("A", 1)])
        self.assertEqual(con.execute("SELECT count(*) FROM order_lines WHERE order_id = ?", (oid,)).fetchone()[0], 1)
