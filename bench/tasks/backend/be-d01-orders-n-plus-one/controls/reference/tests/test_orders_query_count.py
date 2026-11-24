import unittest

from app import db
from app.orders import list_orders


class QueryCountTest(unittest.TestCase):
    def test_query_count_does_not_grow_with_orders(self):
        con = db.connect()
        db.migrate(con)
        con.execute("INSERT INTO customers VALUES (1, 'Ada')")
        for i in range(1, 51):
            con.execute("INSERT INTO orders VALUES (?, 1, '2026-01-01', 'new')", (i,))
            con.execute("INSERT INTO order_items VALUES (?, ?, 'A', 1, 100)", (i, i))
        selects = []
        con.set_trace_callback(lambda s: selects.append(s) if s.lstrip().upper().startswith("SELECT") else None)
        self.assertEqual(len(list_orders(con, 1)), 50)
        self.assertLessEqual(len(selects), 3)
