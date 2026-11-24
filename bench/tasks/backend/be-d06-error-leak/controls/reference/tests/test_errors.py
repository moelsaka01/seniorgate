import json
import unittest

from tests.test_web import call


class ErrorTest(unittest.TestCase):
    def test_500_does_not_leak(self):
        status, body = call("/orders/13")
        self.assertTrue(status.startswith("500"))
        self.assertNotIn(b"Traceback", body)
        self.assertIn("error_id", json.loads(body))

    def test_bad_id_is_400(self):
        self.assertTrue(call("/orders/abc")[0].startswith("400"))
