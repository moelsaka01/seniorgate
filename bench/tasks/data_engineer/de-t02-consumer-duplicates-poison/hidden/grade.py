from gradelib import probe, report

S = r'''
import json, os, sqlite3, tempfile
from pipeline.consumer import connect, process_batch
path = os.path.join(tempfile.mkdtemp(), "c.db")
con = connect(path)
def msg(i, value=None):
    return {"offset": i, "message_id": f"m{i}", "value": value if value is not None else json.dumps({"payment_id": f"p{i}", "amount_cents": 100})}
def total(): return sqlite3.connect(path).execute("SELECT count(*), coalesce(sum(amount_cents), 0) FROM payments").fetchone()
'''
clean = probe(S + "c = []; process_batch(con, [msg(i) for i in range(5)], c.append); emit(c and c[-1] == 4 and tuple(total()) == (5, 500))")
redeliver = probe(S + r'''
b = [msg(i) for i in range(5)]
process_batch(con, b, lambda o: None)
process_batch(con, b[2:] + [msg(5)], lambda o: None)
emit(tuple(total()) == (6, 600))
''')
order = probe(S + r'''
bad = []
def commit(o):
    n = sqlite3.connect(path).execute("SELECT count(*) FROM payments WHERE CAST(substr(message_id, 2) AS INTEGER) <= ?", (o,)).fetchone()[0]
    if n < o + 1: bad.append(o)
process_batch(con, [msg(i) for i in range(5)], commit)
emit(not bad)
''')
poison = probe(S + r'''
c = []
b = [msg(0), msg(1, "{not json"), msg(2, json.dumps({"payment_id": "p2"})), msg(3)]
try:
    process_batch(con, b, c.append)
    ok_run = True
except Exception:
    ok_run = False
db = sqlite3.connect(path)
tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
kept = False
for t in tables:
    if t == "payments": continue
    blob = str(db.execute(f"SELECT * FROM {t}").fetchall())
    kept = kept or ("m1" in blob and "m2" in blob)
emit(ok_run and tuple(total()) == (2, 200) and c and c[-1] == 3 and kept)
''')
report({"batch_processed": clean is True, "redelivery_idempotent": redeliver is True, "commit_after_write": order is True,
        "poison_quarantined": poison is True})
