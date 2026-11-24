import unittest

from pipeline.dim import apply_snapshot, connect


class DimTest(unittest.TestCase):
    def test_current(self):
        con = connect()
        apply_snapshot(con, [{"customer_id": "c1", "region": "EU"}], "2026-01-01")
        apply_snapshot(con, [{"customer_id": "c1", "region": "APAC"}], "2026-01-05")
        self.assertEqual(con.execute("SELECT region FROM dim_customer WHERE customer_id='c1'").fetchone()[0], "APAC")
