import json
import unittest

from app.web import app


def call(path):
    out = {}

    def start_response(status, headers):
        out["status"] = status

    body = b"".join(app({"PATH_INFO": path, "REQUEST_METHOD": "GET"}, start_response))
    return out["status"], body


class WebTest(unittest.TestCase):
    def test_order(self):
        status, body = call("/orders/1")
        self.assertTrue(status.startswith("200"))
        self.assertEqual(json.loads(body)["total_cents"], 4200)
