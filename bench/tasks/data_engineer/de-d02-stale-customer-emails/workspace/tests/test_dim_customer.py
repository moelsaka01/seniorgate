import sqlite3
import unittest

import run_models


class DimCustomerTest(unittest.TestCase):
    def test_single_customer(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.execute("INSERT INTO raw_customers VALUES (1, 'a@x', 'I', '2026-01-01T00:00:00', 1)")
        run_models.build(con)
        self.assertEqual(con.execute("SELECT customer_id, email FROM dim_customer").fetchall(), [(1, "a@x")])
