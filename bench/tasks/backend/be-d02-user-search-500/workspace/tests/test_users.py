import unittest

from app.users import connect, search_users


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.con = connect()
        self.con.executemany("INSERT INTO users VALUES (?,?,?,?)", [
            (1, "Ada Lovelace", "ada@x.io", "2026-01-02"),
            (2, "Alan Turing", "alan@x.io", "2026-01-01"),
            (3, "Grace Hopper", "grace@x.io", "2026-01-03"),
        ])

    def test_prefix(self):
        self.assertEqual([u["id"] for u in search_users(self.con, "a")], [1, 2])

    def test_sort_by_created(self):
        self.assertEqual([u["id"] for u in search_users(self.con, "a", sort="created_at")], [2, 1])
