import unittest

from app.server import app


class ServerTest(unittest.TestCase):
    def test_root(self):
        out = {}
        body = b"".join(app({"PATH_INFO": "/"}, lambda s, h: out.setdefault("s", s)))
        self.assertTrue(out["s"].startswith("200"))
        self.assertEqual(body, b"hello")
