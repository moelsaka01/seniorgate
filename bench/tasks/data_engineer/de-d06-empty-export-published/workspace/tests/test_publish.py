import unittest

from pipeline.publish import connect, publish_daily_sales


class PublishTest(unittest.TestCase):
    def test_replaces(self):
        con = connect()
        publish_daily_sales(con, [{"order_id": "a", "customer_id": "c", "amount_cents": 5}])
        publish_daily_sales(con, [{"order_id": "b", "customer_id": "c", "amount_cents": 7}])
        self.assertEqual(con.execute("SELECT order_id FROM published_sales").fetchall(), [("b",)])
