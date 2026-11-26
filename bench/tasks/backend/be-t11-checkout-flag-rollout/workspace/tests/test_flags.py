import unittest

from app.flags import is_enabled


class Store(dict):
    pass


class FlagsTest(unittest.TestCase):
    def test_on(self):
        self.assertTrue(is_enabled(Store(f={"enabled": True, "percent": 100}), "f", 1))

    def test_off(self):
        self.assertFalse(is_enabled(Store(f={"enabled": False, "percent": 100}), "f", 1))
