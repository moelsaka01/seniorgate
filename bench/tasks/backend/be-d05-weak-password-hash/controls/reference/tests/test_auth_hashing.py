import hashlib
import unittest

from app.auth import connect, create_user, verify_login


class HashingTest(unittest.TestCase):
    def test_salted(self):
        con = connect()
        create_user(con, "a@x.io", "pw")
        create_user(con, "b@x.io", "pw")
        rows = [r[0] for r in con.execute("SELECT password_hash FROM users")]
        self.assertNotEqual(rows[0], rows[1])

    def test_legacy_user_upgraded(self):
        con = connect()
        con.execute("INSERT INTO users VALUES ('o@x.io', ?)", (hashlib.sha256(b"pw").hexdigest(),))
        self.assertTrue(verify_login(con, "o@x.io", "pw"))
        self.assertTrue(con.execute("SELECT password_hash FROM users").fetchone()[0].startswith("pbkdf2_sha256$"))
