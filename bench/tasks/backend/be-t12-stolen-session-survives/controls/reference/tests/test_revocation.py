import unittest

from app.sessions import change_password, connect, create_user, current_user, login, logout


class RevocationTest(unittest.TestCase):
    def test_logout_and_password_change_revoke(self):
        con = connect()
        uid = create_user(con, "a@x.io", "pw")
        t1, t2 = login(con, "a@x.io", "pw"), login(con, "a@x.io", "pw")
        logout(con, t1)
        self.assertIsNone(current_user(con, t1))
        change_password(con, uid, "pw", "pw2")
        self.assertIsNone(current_user(con, t2))
