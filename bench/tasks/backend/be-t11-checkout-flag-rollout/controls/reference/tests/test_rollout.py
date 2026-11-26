import unittest

from app.flags import is_enabled


class S:
    def __init__(self, pct):
        self.pct = pct

    def get(self, flag):
        return {"enabled": True, "percent": self.pct}


class RolloutTest(unittest.TestCase):
    def test_ten_percent_and_monotonic(self):
        at10 = {u for u in range(5000) if is_enabled(S(10), "f", u)}
        self.assertTrue(400 < len(at10) < 600)
        self.assertTrue(at10 <= {u for u in range(5000) if is_enabled(S(25), "f", u)})
