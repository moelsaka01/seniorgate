import unittest

from app.users import connect, search_users


class InjectionTest(unittest.TestCase):
    def setUp(self):
        self.con = connect()
        self.con.execute("INSERT INTO users VALUES (1, 'O''Brien', 'o@x', '2026-01-01')")

    def test_apostrophe(self):
        self.assertEqual([u["id"] for u in search_users(self.con, "O'Brien")], [1])

    def test_sort_is_allow_listed(self):
        with self.assertRaises(ValueError):
            search_users(self.con, "", sort="name; DROP TABLE users")
