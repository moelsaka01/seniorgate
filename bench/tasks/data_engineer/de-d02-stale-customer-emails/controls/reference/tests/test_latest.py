import sqlite3
import unittest

import run_models


class LatestTest(unittest.TestCase):
    def test_latest_wins_and_deletes_drop(self):
        con = sqlite3.connect(":memory:")
        run_models.seed(con)
        con.executemany("INSERT INTO raw_customers VALUES (?,?,?,?,?)", [
            (1, "z-old@x", "I", "2026-01-01", 1), (1, "a-new@x", "U", "2026-01-02", 2),
            (2, "b@x", "I", "2026-01-01", 3), (2, "b@x", "D", "2026-01-03", 4)])
        run_models.build(con)
        self.assertEqual(con.execute("SELECT customer_id, email FROM dim_customer").fetchall(), [(1, "a-new@x")])
