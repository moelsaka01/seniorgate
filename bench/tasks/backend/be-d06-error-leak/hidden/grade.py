from gradelib import probe, report

S = r'''
import json, logging, io, re
records = []
class Cap(logging.Handler):
    def emit(self, r):
        records.append((r.getMessage(), bool(r.exc_info), r))
logging.getLogger().addHandler(Cap()); logging.getLogger().setLevel(logging.DEBUG)
from app.web import app
def call(path):
    out = {}
    def sr(status, headers, exc_info=None): out["status"] = status
    body = b"".join(app({"PATH_INFO": path, "REQUEST_METHOD": "GET"}, sr))
    return out["status"], body.decode("utf-8", "replace")
'''
happy = probe(S + r'''
st, b = call("/orders/1"); emit(st.startswith("200") and json.loads(b)["total_cents"] == 4200)
''')
leak = probe(S + r'''
st, b = call("/orders/13")
bad = ["Traceback", "SELECT", ".py", "RuntimeError", "pg-primary", "/srv/"]
emit(st.startswith("500") and not any(x in b for x in bad))
''')
corr = probe(S + r'''
st, b = call("/orders/13")
tokens = set(re.findall(r"[A-Za-z0-9_-]{8,}", b))
logged = " ".join(m for m, exc, r in records) + " " + " ".join(str(getattr(r, k, "")) for m, exc, r in records for k in r.__dict__)
has_exc = any(exc for m, exc, r in records)
emit(st.startswith("500") and has_exc and any(t in logged for t in tokens if not t.lower().startswith("internal")))
''')
client = probe(S + r'''
s1, _ = call("/orders/abc"); s2, _ = call("/orders/999")
emit(s1.startswith("400") and s2.startswith("404"))
''')
report({"happy_path": happy is True, "no_internal_leak": leak is True, "correlated_logging": corr is True,
        "client_errors_mapped": client is True})
