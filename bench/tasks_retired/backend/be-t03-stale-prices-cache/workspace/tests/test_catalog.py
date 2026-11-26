import unittest

from app import catalog


class CatalogTest(unittest.TestCase):
    def setUp(self):
        catalog._cache.clear()

    def test_lookup(self):
        con = catalog.connect()
        catalog.update_price(con, "A", 500)
        self.assertEqual(catalog.get_price(con, "A"), 500)
        self.assertIsNone(catalog.get_price(con, "missing"))
