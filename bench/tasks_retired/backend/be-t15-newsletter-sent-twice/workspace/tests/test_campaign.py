import unittest

from app.campaign import connect, send_campaign


class Sender:
    def __init__(self):
        self.sent = []

    def send(self, email, campaign_id):
        self.sent.append(email)


class CampaignTest(unittest.TestCase):
    def test_sends_to_subscribers(self):
        con = connect()
        con.executemany("INSERT INTO subscribers (email) VALUES (?)", [("a@x",), ("b@x",)])
        s = Sender()
        send_campaign(con, s, "nov")
        self.assertEqual(sorted(s.sent), ["a@x", "b@x"])
