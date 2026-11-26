import unittest

from pipeline.backfill import connect, write_partitions


class BackfillTest(unittest.TestCase):
    def test_write(self):
        con = connect()
        write_partitions(con, [{"usage_date": "2026-03-01", "account_id": 1, "units": 5}])
        self.assertEqual(con.execute("SELECT units FROM fact_usage").fetchall(), [(5,)])
