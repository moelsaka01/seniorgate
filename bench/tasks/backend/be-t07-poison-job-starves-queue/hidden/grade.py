from gradelib import probe, report

S = r'''
from app.worker import connect, enqueue, run_once
con = connect()
ok_seen = []
def bad(p): raise ValueError("malformed payload")
H = {"bad": bad, "ok": ok_seen.append}
def row(i): return con.execute("SELECT status, attempts, run_after, last_error FROM jobs WHERE id = ?", (i,)).fetchone()
'''
runs = probe(S + "j = enqueue(con, 'ok', {'n': 1}); run_once(con, H, 1000.0); emit(row(j)[0] == 'done' and ok_seen == [{'n': 1}])")
starve = probe(S + r'''
b = enqueue(con, "bad", {}); g = enqueue(con, "ok", {"n": 2})
for _ in range(3):
    run_once(con, H, 1000.0)
emit(row(g)[0] == "done")
''')
backoff = probe(S + r'''
b = enqueue(con, "bad", {})
run_once(con, H, 1000.0)
ra1 = row(b)[2]
t = max(ra1, 1000.0) + 0.001
run_once(con, H, t)
ra2 = row(b)[2]
emit(ra1 > 1000.0 and ra2 - t > ra1 - 1000.0)
''')
dead = probe(S + r'''
b = enqueue(con, "bad", {})
t = 1000.0
for _ in range(60):
    run_once(con, H, t)
    t = max(t, (row(b)[2] or 0)) + 1.0
st, att, ra, err = row(b)
before = att
picked = run_once(con, H, t + 10 ** 7)
emit(st not in ("pending", "done") and 1 <= att <= 25 and err and "malformed" in err and row(b)[1] == before)
''', timeout=120)
report({"jobs_still_run": runs is True, "no_starvation": starve is True, "backoff": backoff is True, "dead_letter": dead is True})
