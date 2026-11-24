import sqlite3
import unittest

import run_models


class ReconcileTest(unittest.TestCase):
    def test_total_matches_order_lines(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO dim_product VALUES (1, 'books')")
        con.executemany("INSERT INTO order_lines VALUES (?,?,?,?,?)", [(1, 1, 1, 1000, None), (2, 9, 1, 500, 0)])
        run_models.build(con)
        total = con.execute("SELECT sum(revenue_cents) FROM rpt_revenue_by_category").fetchone()[0]
        self.assertEqual(total, 1500)
