import unittest

from pipeline.backfill import connect, write_partitions


class OverwriteTest(unittest.TestCase):
    def test_backfill_keeps_other_days(self):
        con = connect()
        write_partitions(con, [{"usage_date": "2026-04-01", "account_id": 1, "units": 5}])
        write_partitions(con, [{"usage_date": "2026-03-01", "account_id": 1, "units": 7}])
        self.assertEqual(con.execute("SELECT count(*) FROM fact_usage").fetchone()[0], 2)
