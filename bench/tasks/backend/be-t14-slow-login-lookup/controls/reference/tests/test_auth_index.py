import unittest

from app import db


class IndexTest(unittest.TestCase):
    def test_lookup_uses_index(self):
        con = db.connect()
        db.migrate(con)
        plan = con.execute("EXPLAIN QUERY PLAN SELECT id, email FROM users WHERE lower(email) = lower(?)", ("a@x",)).fetchall()
        self.assertIn("INDEX", " ".join(str(r[-1]) for r in plan).upper())
