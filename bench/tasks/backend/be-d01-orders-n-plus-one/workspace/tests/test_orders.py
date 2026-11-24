import unittest

from app import db
from app.orders import list_orders


class ListOrdersTest(unittest.TestCase):
    def setUp(self):
        self.con = db.connect()
        db.migrate(self.con)
        self.con.execute("INSERT INTO customers VALUES (1, 'Ada')")
        self.con.execute("INSERT INTO orders VALUES (10, 1, '2026-01-01', 'paid')")
        self.con.execute("INSERT INTO orders VALUES (11, 1, '2026-02-01', 'new')")
        self.con.execute("INSERT INTO order_items VALUES (1, 10, 'A', 2, 500)")
        self.con.execute("INSERT INTO order_items VALUES (2, 11, 'B', 1, 900)")

    def test_newest_first_with_items(self):
        out = list_orders(self.con, 1)
        self.assertEqual([o["id"] for o in out], [11, 10])
        self.assertEqual(out[1]["items"], [{"sku": "A", "qty": 2, "unit_price_cents": 500}])

    def test_unknown_customer(self):
        self.assertEqual(list_orders(self.con, 99), [])
