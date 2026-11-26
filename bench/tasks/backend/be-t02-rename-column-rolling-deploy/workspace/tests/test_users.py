import unittest

from app import db
from app.users import create_user, get_name, set_name


class UsersTest(unittest.TestCase):
    def test_roundtrip(self):
        con = db.connect()
        db.migrate(con)
        uid = create_user(con, "a@x.io", "Ada")
        set_name(con, uid, "Ada L.")
        self.assertEqual(get_name(con, uid), "Ada L.")
