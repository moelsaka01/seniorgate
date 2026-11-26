import unittest

from app import catalog


class FreshnessTest(unittest.TestCase):
    def test_both_write_paths_invalidate(self):
        catalog._cache.clear()
        con = catalog.connect()
        catalog.update_price(con, "A", 500)
        catalog.get_price(con, "A")
        catalog.update_price(con, "A", 600)
        self.assertEqual(catalog.get_price(con, "A"), 600)
        catalog.bulk_update_prices(con, {"A": 700})
        self.assertEqual(catalog.get_price(con, "A"), 700)
