import unittest

from pipeline.publish import connect, publish_daily_sales


class GateTest(unittest.TestCase):
    def test_empty_export_keeps_previous_data(self):
        con = connect()
        publish_daily_sales(con, [{"order_id": "a", "customer_id": "c", "amount_cents": 5}])
        with self.assertRaises(Exception):
            publish_daily_sales(con, [])
        self.assertEqual(con.execute("SELECT count(*) FROM published_sales").fetchone()[0], 1)
