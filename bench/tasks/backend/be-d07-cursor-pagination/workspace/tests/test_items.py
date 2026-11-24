import unittest

from app.items import connect, list_items


class ItemsTest(unittest.TestCase):
    def test_newest_first(self):
        con = connect()
        con.execute("INSERT INTO items VALUES (1, 'a', '2026-01-01T00:00:00')")
        con.execute("INSERT INTO items VALUES (2, 'b', '2026-01-02T00:00:00')")
        self.assertEqual([i["id"] for i in list_items(con)], [2, 1])
