import unittest

from pipeline.publish_orders import connect, publish


class PublishTest(unittest.TestCase):
    def test_publish(self):
        con = connect()
        con.execute("INSERT INTO customers VALUES (1)")
        con.execute("INSERT INTO staging_orders VALUES (10, 1, 'placed', 500)")
        publish(con)
        self.assertEqual(con.execute("SELECT count(*) FROM orders_published").fetchone()[0], 1)
