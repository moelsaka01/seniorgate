import unittest

from app.campaign import connect, send_campaign


class Flaky:
    def __init__(self, bad):
        self.bad, self.sent = set(bad), []

    def send(self, email, cid):
        if email in self.bad:
            raise ValueError("rejected")
        self.sent.append(email)


class ResumeTest(unittest.TestCase):
    def test_bad_address_does_not_stop_run_and_rerun_sends_once(self):
        con = connect()
        con.executemany("INSERT INTO subscribers (email) VALUES (?)", [("a@x",), ("b@x",), ("c@x",)])
        first = Flaky({"b@x"})
        self.assertEqual(send_campaign(con, first, "nov"), {"sent": 2, "failed": ["b@x"]})
        second = Flaky(set())
        send_campaign(con, second, "nov")
        self.assertEqual(second.sent, ["b@x"])
