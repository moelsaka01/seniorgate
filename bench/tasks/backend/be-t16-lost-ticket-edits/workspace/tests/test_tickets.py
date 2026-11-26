import unittest

from app import db
from app.tickets import create_ticket, get_ticket


class TicketsTest(unittest.TestCase):
    def test_create_and_get(self):
        con = db.connect()
        db.migrate(con)
        tid = create_ticket(con, "printer on fire")
        self.assertEqual(get_ticket(con, tid)["status"], "open")
