from gradelib import probe, report

S = r'''
import datetime as dt, random
from pipeline.metrics import connect, dashboard_active_users, exec_report_active_users
con = connect()
rnd = random.Random(5)
users = [(i, 1 if i % 9 == 0 else 0) for i in range(1, 301)]
con.executemany("INSERT INTO users VALUES (?, ?)", users)
base = dt.date(2026, 3, 1)
ev = []
for _ in range(4000):
    u = rnd.randint(1, 300); d = base + dt.timedelta(days=rnd.randint(0, 90))
    ev.append((u, rnd.choice(["open", "buy", "heartbeat", "heartbeat", "view"]), d.isoformat()))
con.executemany("INSERT INTO events VALUES (?, ?, ?)", ev)
test_ids = {u for u, t in users if t}
def truth(as_of):
    a = dt.date.fromisoformat(as_of); lo = a - dt.timedelta(days=27)
    return len({u for u, n, d in ev if n != "heartbeat" and u not in test_ids and lo <= dt.date.fromisoformat(d) <= a})
DATES = [(base + dt.timedelta(days=k)).isoformat() for k in range(20, 95, 7)]
'''
shape = probe(S + "emit(all(isinstance(f(con, '2026-04-15'), int) for f in (dashboard_active_users, exec_report_active_users)))")
dash = probe(S + "emit(all(dashboard_active_users(con, d) == truth(d) for d in DATES))")
exe = probe(S + "emit(all(exec_report_active_users(con, d) == truth(d) for d in DATES))")
edges = probe(r'''
from pipeline.metrics import connect, dashboard_active_users, exec_report_active_users
con = connect()
con.executemany("INSERT INTO users VALUES (?, 0)", [(1,), (2,)])
con.executemany("INSERT INTO events VALUES (?, 'open', ?)", [(1, "2026-04-03"), (2, "2026-04-02")])
emit(dashboard_active_users(con, "2026-04-30") == 1 and exec_report_active_users(con, "2026-04-30") == 1)
''')
report({"returns_counts": shape is True, "dashboard_correct": dash is True, "exec_correct": exe is True, "window_edges": edges is True})
