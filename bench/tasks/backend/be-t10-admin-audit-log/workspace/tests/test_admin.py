import unittest

from app.admin import change_role, connect, disable_user


class AdminTest(unittest.TestCase):
    def test_actions(self):
        con = connect()
        con.execute("INSERT INTO users (id, email, role) VALUES (1, 'a@x', 'viewer')")
        change_role(con, "boss@x", 1, "editor")
        disable_user(con, "boss@x", 1)
        self.assertEqual(con.execute("SELECT role, disabled FROM users").fetchone(), ("editor", 1))
