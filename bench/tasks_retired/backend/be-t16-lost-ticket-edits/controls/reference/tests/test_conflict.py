import unittest

from app import db
from app.tickets import Conflict, create_ticket, get_ticket, update_ticket


class ConflictTest(unittest.TestCase):
    def test_stale_edit_conflicts(self):
        con = db.connect()
        db.migrate(con)
        tid = create_ticket(con, "t")
        a, b = get_ticket(con, tid), get_ticket(con, tid)
        update_ticket(con, tid, {"assignee": "ann"}, a["version"])
        with self.assertRaises(Conflict):
            update_ticket(con, tid, {"assignee": "bob"}, b["version"])
