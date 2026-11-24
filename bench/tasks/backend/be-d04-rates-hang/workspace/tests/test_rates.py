import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.rates import fetch_rates


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"rates": {"EUR": 0.9}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class RatesTest(unittest.TestCase):
    def test_fetch(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self.assertEqual(fetch_rates(f"http://127.0.0.1:{srv.server_port}"), {"EUR": 0.9})
        finally:
            srv.shutdown()
