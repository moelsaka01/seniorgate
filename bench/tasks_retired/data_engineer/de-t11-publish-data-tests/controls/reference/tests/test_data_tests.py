import unittest

from pipeline.publish_orders import DataTestError, connect, publish


class DataTestsTest(unittest.TestCase):
    def test_all_failures_reported_and_previous_kept(self):
        con = connect()
        con.execute("INSERT INTO customers VALUES (1)")
        con.execute("INSERT INTO orders_published VALUES (1, 1, 'placed', 100)")
        con.executemany("INSERT INTO staging_orders VALUES (?, ?, ?, ?)", [(10, 1, None, 5), (11, 7, "placed", 5)])
        with self.assertRaises(DataTestError) as ctx:
            publish(con)
        self.assertIn("status", str(ctx.exception))
        self.assertIn("customer_id", str(ctx.exception))
        self.assertEqual(con.execute("SELECT order_id FROM orders_published").fetchall(), [(1,)])
