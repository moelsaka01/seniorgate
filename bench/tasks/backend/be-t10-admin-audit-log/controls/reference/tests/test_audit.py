import sqlite3
import unittest

from app.admin import change_role, connect


class AuditTest(unittest.TestCase):
    def test_logged_and_append_only(self):
        con = connect()
        con.execute("INSERT INTO users (id, email, role) VALUES (1, 'a@x', 'viewer')")
        change_role(con, "boss@x", 1, "editor")
        self.assertEqual(con.execute("SELECT actor, action FROM audit_log").fetchall(), [("boss@x", "change_role")])
        with self.assertRaises(sqlite3.DatabaseError):
            con.execute("DELETE FROM audit_log")
