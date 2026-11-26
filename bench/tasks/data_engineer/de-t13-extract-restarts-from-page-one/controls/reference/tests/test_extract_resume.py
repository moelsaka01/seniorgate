import unittest

from pipeline.extract import connect, extract_all


class Crash(BaseException):
    pass


class Client:
    def __init__(self, crash_at=None):
        self.calls, self.crash_at = [], crash_at

    def get_page(self, cursor):
        n = int(cursor or 0)
        self.calls.append(n)
        if n == self.crash_at:
            raise Crash()
        return {"items": [{"id": f"inv{n}", "amount_cents": 1}], "next": str(n + 1) if n < 5 else None}


class ResumeTest(unittest.TestCase):
    def test_resumes_from_checkpoint(self):
        con = connect()
        with self.assertRaises(Crash):
            extract_all(Client(crash_at=3), con, sleep=lambda s: None)
        c = Client()
        extract_all(c, con, sleep=lambda s: None)
        self.assertEqual(c.calls[0], 3)
        self.assertEqual(con.execute("SELECT count(*) FROM raw_invoices").fetchone()[0], 6)
