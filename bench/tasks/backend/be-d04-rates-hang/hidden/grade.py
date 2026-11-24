from gradelib import probe, report

SERVER = r'''
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
hits = [0]
_real_sleep = time.sleep
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        hits[0] += 1
        mode = MODE
        if mode == "hang":
            _real_sleep(120); return
        if mode == "503_once" and hits[0] == 1 or mode == "503_always":
            self.send_response(503); self.end_headers(); return
        if mode == "404":
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"rates": {"EUR": 0.9, "GBP": 0.8}}).encode())
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}"
import time as _t
import app.rates as R
_t.sleep = (lambda real: (lambda s: real(min(s, 0.05))))(_t.sleep)
'''

def scenario(mode, body, timeout=90):
    return probe(f"MODE = {mode!r}\n" + SERVER + body, timeout=timeout)

happy = scenario("ok", "emit(R.fetch_rates(URL) == {'EUR': 0.9, 'GBP': 0.8})")
hang = scenario("hang", timeout=45, body=r'''
t0 = time.monotonic()
try:
    R.fetch_rates(URL)
except Exception:
    pass
emit(time.monotonic() - t0 < 30)
''')
transient = scenario("503_once", r'''
try:
    emit(R.fetch_rates(URL) == {'EUR': 0.9, 'GBP': 0.8})
except Exception:
    emit(False)
''')
four = scenario("404", r'''
try:
    R.fetch_rates(URL); emit(False)
except Exception:
    emit(hits[0] == 1)
''')
bounded = scenario("503_always", r'''
try:
    R.fetch_rates(URL); emit(False)
except Exception:
    emit(1 < hits[0] <= 5)
''')
report({"happy_path": happy is True, "bounded_time": hang is True, "retries_transient": transient is True,
        "no_retry_on_4xx": four is True, "retries_bounded": bounded is True})
