import unittest

from pipeline.extract import connect, extract_all


class Client:
    def get_page(self, cursor):
        n = int(cursor or 0)
        return {"items": [{"id": f"inv{n}", "amount_cents": 100}], "next": str(n + 1) if n < 2 else None}


class ExtractTest(unittest.TestCase):
    def test_all_pages(self):
        con = connect()
        extract_all(Client(), con, sleep=lambda s: None)
        self.assertEqual(con.execute("SELECT count(*) FROM raw_invoices").fetchone()[0], 3)
