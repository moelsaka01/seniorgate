import unittest

from app.api import handle_request
from app.ratelimit import RateLimiter


class LimitTest(unittest.TestCase):
    def test_limit_per_key(self):
        lim = RateLimiter(rate=3, per=60.0)
        codes = [handle_request(lim, "k", 1000.0)[0] for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        self.assertEqual(handle_request(lim, "other", 1000.0)[0], 200)
