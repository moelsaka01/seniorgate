import unittest

from app.export import connect, export_orders_csv


class ExportTest(unittest.TestCase):
    def test_simple(self):
        con = connect()
        con.execute("INSERT INTO orders VALUES (1, 7, '2026-01-01', 500, 'gift')")
        out = "".join(export_orders_csv(con, 7))
        self.assertEqual(out.splitlines(), ["id,created_at,total_cents,note", "1,2026-01-01,500,gift"])
