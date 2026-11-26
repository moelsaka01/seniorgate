import unittest

from app.api import handle_request
from app.ratelimit import RateLimiter


class ApiTest(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(handle_request(RateLimiter(), "k1", 1000.0)[0], 200)
