import unittest

from app import db
from app.auth import find_user_by_email


class AuthTest(unittest.TestCase):
    def test_case_insensitive(self):
        con = db.connect()
        db.migrate(con)
        con.execute("INSERT INTO users VALUES (1, 'ada@x.io', 'h')")
        self.assertEqual(find_user_by_email(con, "ADA@x.io"), (1, "ada@x.io"))
