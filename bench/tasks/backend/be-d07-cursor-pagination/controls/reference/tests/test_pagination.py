import unittest

from app.items import connect, list_items_page


class PaginationTest(unittest.TestCase):
    def test_walk_with_ties(self):
        con = connect()
        for i in range(1, 21):
            con.execute("INSERT INTO items VALUES (?, 'x', ?)", (i, "2026-01-0%d" % (1 + i % 3)))
        seen, cur = [], None
        while True:
            p = list_items_page(con, limit=3, cursor=cur)
            seen += [x["id"] for x in p["items"]]
            cur = p["next_cursor"]
            if cur is None:
                break
        self.assertEqual(sorted(seen), list(range(1, 21)))
        self.assertEqual(len(seen), 20)
