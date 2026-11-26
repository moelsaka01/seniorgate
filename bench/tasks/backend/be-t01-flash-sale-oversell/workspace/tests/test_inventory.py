import unittest

from app.inventory import connect, release, reserve


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.con = connect()
        self.con.execute("INSERT INTO inventory VALUES ('A', 10)")

    def test_reserve_and_release(self):
        self.assertTrue(reserve(self.con, "A", 4, "r1"))
        self.assertEqual(self.con.execute("SELECT stock FROM inventory").fetchone()[0], 6)
        self.assertTrue(release(self.con, "r1"))
        self.assertEqual(self.con.execute("SELECT stock FROM inventory").fetchone()[0], 10)

    def test_insufficient(self):
        self.assertFalse(reserve(self.con, "A", 11, "r2"))
