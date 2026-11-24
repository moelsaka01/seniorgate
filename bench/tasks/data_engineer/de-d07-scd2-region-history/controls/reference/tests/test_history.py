import unittest

from pipeline.dim import apply_snapshot, connect, region_at


class HistoryTest(unittest.TestCase):
    def test_point_in_time(self):
        con = connect()
        apply_snapshot(con, [{"customer_id": "c1", "region": "EU"}], "2026-01-01")
        apply_snapshot(con, [{"customer_id": "c1", "region": "APAC"}], "2026-01-05")
        self.assertEqual(region_at(con, "c1", "2026-01-04"), "EU")
        self.assertEqual(region_at(con, "c1", "2026-01-05"), "APAC")
