import sqlite3
import unittest

import run_models


class RevenueTest(unittest.TestCase):
    def test_by_category(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO dim_product VALUES (1, 'books')")
        con.execute("INSERT INTO order_lines VALUES (1, 1, 2, 1000, 100)")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT category, revenue_cents FROM rpt_revenue_by_category").fetchall(), [("books", 1900)])
