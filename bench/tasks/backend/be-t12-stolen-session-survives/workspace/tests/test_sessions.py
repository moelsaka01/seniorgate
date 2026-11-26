import unittest

from app.sessions import connect, create_user, current_user, login


class SessionsTest(unittest.TestCase):
    def test_login(self):
        con = connect()
        uid = create_user(con, "a@x.io", "pw")
        tok = login(con, "a@x.io", "pw")
        self.assertEqual(current_user(con, tok), uid)
        self.assertIsNone(login(con, "a@x.io", "wrong"))
