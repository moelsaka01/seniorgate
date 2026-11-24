import unittest

from app.auth import connect, create_user, verify_login


class AuthTest(unittest.TestCase):
    def test_roundtrip(self):
        con = connect()
        create_user(con, "a@x.io", "correct horse")
        self.assertTrue(verify_login(con, "A@x.io", "correct horse"))
        self.assertFalse(verify_login(con, "a@x.io", "wrong"))
        self.assertFalse(verify_login(con, "nobody@x.io", "x"))
