import unittest

from app.inventory import connect, release, reserve


class SafetyTest(unittest.TestCase):
    def test_double_release_returns_stock_once(self):
        con = connect()
        con.execute("INSERT INTO inventory VALUES ('A', 10)")
        reserve(con, "A", 4, "r1")
        release(con, "r1")
        self.assertFalse(release(con, "r1"))
        self.assertEqual(con.execute("SELECT stock FROM inventory").fetchone()[0], 10)
