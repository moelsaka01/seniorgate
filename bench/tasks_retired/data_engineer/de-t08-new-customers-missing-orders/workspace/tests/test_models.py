import sqlite3
import unittest

import run_models


class ModelsTest(unittest.TestCase):
    def test_known_customer(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO dim_customer VALUES (1, 'smb', '2026-01-01', 1)")
        con.execute("INSERT INTO orders VALUES (10, 1, 500)")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT segment, revenue_cents FROM b_rpt_segment_revenue").fetchall(), [("smb", 500)])
