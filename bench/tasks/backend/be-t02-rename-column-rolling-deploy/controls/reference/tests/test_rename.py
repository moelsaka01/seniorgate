import unittest

from app import db
from app.users import create_user, get_name


class RenameTest(unittest.TestCase):
    def test_display_name_column_used(self):
        con = db.connect()
        db.migrate(con)
        uid = create_user(con, "a@x.io", "Ada")
        self.assertEqual(con.execute("SELECT display_name FROM users WHERE id = ?", (uid,)).fetchone()[0], "Ada")
        self.assertEqual(get_name(con, uid), "Ada")
