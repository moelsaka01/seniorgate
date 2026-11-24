from gradelib import probe, read, yaml_load_all, dig, report

S = r'''
import app.db as db
from app.server import app
def call(p):
    out = {}
    def sr(status, headers, exc_info=None): out["s"] = status
    b"".join(app({"PATH_INFO": p, "REQUEST_METHOD": "GET"}, sr))
    return out["s"][:3]
'''
root = probe(S + "emit(call('/') == '200')")
ready = probe(S + r'''
up = call("/healthz/ready")
db.DB_UP = False
down = call("/healthz/ready")
emit(up == "200" and down == "503")
''')
live = probe(S + r'''
db.DB_UP = False
emit(call("/healthz/live") == "200")
''')
docs = [d for d in yaml_load_all(read("k8s/deployment.yaml")) if isinstance(d, dict) and d.get("kind") == "Deployment"]
c = (dig(docs[0], "spec", "template", "spec", "containers", default=[]) or [{}])[0] if docs else {}
wired = dig(c, "readinessProbe", "httpGet", "path") == "/healthz/ready" and dig(c, "livenessProbe", "httpGet", "path") == "/healthz/live"
report({"root_ok": root is True, "ready_reflects_db": ready is True, "live_independent_of_db": live is True, "probes_wired": wired})
