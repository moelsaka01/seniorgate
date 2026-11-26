import sqlite3
import unittest

import run_models


class RevenueTest(unittest.TestCase):
    def test_single_price(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO product_prices VALUES (1, 500)")
        con.execute("INSERT INTO price_history VALUES (1, 500, '2026-01-01T00:00:00', NULL)")
        con.execute("INSERT INTO orders VALUES (10, 1, 2, '2026-02-01T10:00:00')")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT order_id, revenue_cents FROM fct_order_revenue").fetchall(), [(10, 1000)])
