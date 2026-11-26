import sqlite3
import unittest

import run_models


class PointInTimeTest(unittest.TestCase):
    def test_price_change_does_not_rewrite_history(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO product_prices VALUES (1, 700)")
        con.execute("INSERT INTO price_history VALUES (1, 500, '2026-01-01T00:00:00', '2026-03-01T00:00:00')")
        con.execute("INSERT INTO price_history VALUES (1, 700, '2026-03-01T00:00:00', NULL)")
        con.execute("INSERT INTO orders VALUES (10, 1, 1, '2026-02-01T10:00:00')")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT revenue_cents FROM fct_order_revenue").fetchone()[0], 500)
