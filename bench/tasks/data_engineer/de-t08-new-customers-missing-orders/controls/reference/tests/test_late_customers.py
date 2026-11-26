import sqlite3
import unittest

import run_models


class LateCustomerTest(unittest.TestCase):
    def test_unknown_customer_kept_and_history_not_duplicated(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO dim_customer VALUES (1, 'smb', '2026-01-01', 0)")
        con.execute("INSERT INTO dim_customer VALUES (1, 'enterprise', '2026-03-01', 1)")
        con.execute("INSERT INTO orders VALUES (10, 1, 500)")
        con.execute("INSERT INTO orders VALUES (11, 77, 100)")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT sum(revenue_cents) FROM b_rpt_segment_revenue").fetchone()[0], 600)
