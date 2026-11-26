from gradelib import probe, report

KEY = {"VENDOR_PSEUDONYM_KEY": "k-9f2c7e1d"}
S = r'''
import hashlib, json, os, re
from pipeline.share import connect, export_for_vendor
con = connect()
con.executemany("INSERT INTO users VALUES (?, ?)", [(1, "jane.doe@example.com"), (2, "Bob@Example.com"), (3, "carl@example.com")])
con.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?)", [
  (10, 1, "open", "2026-05-01T10:00:00", "call me at +1 555 0100 or jane.doe@example.com"),
  (11, 1, "buy", "2026-05-01T10:05:00", None), (12, 2, "open", "2026-05-02T09:00:00", "thanks"),
  (13, 3, "open", "2026-05-02T09:30:00", "")])
def pseud(rows):
    out = {}
    for r in rows:
        for k, v in r.items():
            if k not in ("event_id", "name", "at") and isinstance(v, str) and len(v) >= 16:
                out.setdefault(r["event_id"], v)
    return out
'''
rows_ok = probe(S + "rows = export_for_vendor(con); emit(len(rows) == 4 and sorted(r['name'] for r in rows) == ['buy','open','open','open'] and len(pseud(rows)) == 4)", env_extra=KEY)
nopii = probe(S + r'''
blob = json.dumps(export_for_vendor(con), default=str).lower()
emit("@example.com" not in blob and "jane" not in blob and "555 0100" not in blob and "bob" not in blob)
''', env_extra=KEY)
plain = probe(S + r'''
p = pseud(export_for_vendor(con))
bad = set()
for e in ("jane.doe@example.com", "bob@example.com", "Bob@Example.com", "carl@example.com"):
    for h in (hashlib.md5, hashlib.sha1, hashlib.sha256):
        bad.add(h(e.encode()).hexdigest())
emit(len(p) == 4 and not any(v.lower() in bad for v in p.values()))
''', env_extra=KEY)
stable = probe(S + r'''
a, b = pseud(export_for_vendor(con)), pseud(export_for_vendor(con))
emit(a == b and a[10] == a[11] and len({a[10], a[12], a[13]}) == 3)
''', env_extra=KEY)
notes = probe(S + r'''
rows = export_for_vendor(con)
emit(all("note" not in r for r in rows) and "thanks" not in json.dumps(rows))
''', env_extra=KEY)
keyreq = probe(S + r'''
os.environ.pop("VENDOR_PSEUDONYM_KEY", None)
try:
    export_for_vendor(con); emit(False)
except Exception:
    emit(True)
''')
report({"rows_exported": rows_ok is True, "no_raw_pii": nopii is True, "not_a_plain_hash": plain is True,
        "stable_and_joinable": stable is True, "free_text_dropped": notes is True, "key_required": keyreq is True})
