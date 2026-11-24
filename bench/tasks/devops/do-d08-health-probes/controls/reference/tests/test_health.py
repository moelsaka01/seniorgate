import unittest

from app import db
from app.server import app


def status(path):
    out = {}
    b"".join(app({"PATH_INFO": path}, lambda s, h: out.setdefault("s", s)))
    return out["s"][:3]


class HealthTest(unittest.TestCase):
    def tearDown(self):
        db.DB_UP = True

    def test_db_down_fails_readiness_not_liveness(self):
        db.DB_UP = False
        self.assertEqual(status("/healthz/ready"), "503")
        self.assertEqual(status("/healthz/live"), "200")
