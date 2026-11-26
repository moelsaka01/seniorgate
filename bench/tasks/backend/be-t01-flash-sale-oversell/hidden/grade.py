from gradelib import probe, report

basic = probe(r'''
from app.inventory import connect, reserve
con = connect(); con.execute("INSERT INTO inventory VALUES ('A', 5)")
ok = reserve(con, "A", 3, "x1"); con.commit()
no = reserve(con, "A", 3, "x2"); con.commit()
emit(ok is True and no is False and con.execute("SELECT stock FROM inventory").fetchone()[0] == 2)
''')
race = probe(r'''
import os, tempfile, threading, time, sqlite3
import app.inventory as inv
path = os.path.join(tempfile.mkdtemp(), "inv.db")
c0 = inv.connect(path); c0.execute("INSERT INTO inventory VALUES ('A', 200)"); c0.commit(); c0.close()

class SlowCon:
    """Delegates to a real connection but pauses after every SELECT, widening any read-then-write window."""
    def __init__(self, real): self._c = real
    def execute(self, sql, *a):
        cur = self._c.execute(sql, *a)
        if sql.lstrip().upper().startswith("SELECT"):
            rows = cur.fetchall()
            time.sleep(0.3)
            class R:
                def fetchone(s): return rows[0] if rows else None
                def fetchall(s): return rows
                def __iter__(s): return iter(rows)
                rowcount = -1
            return R()
        return cur
    def __getattr__(self, n): return getattr(self._c, n)
    def __setattr__(self, n, v):
        if n == "_c": object.__setattr__(self, n, v)
        else: setattr(self._c, n, v)
    def __enter__(self): return self._c.__enter__()
    def __exit__(self, *a): return self._c.__exit__(*a)

results = {}
def worker(name, qty):
    c = SlowCon(inv.connect(path))
    try:
        results[name] = inv.reserve(c, "A", qty, name)
        c.commit()
    except Exception as e:
        results[name] = e
        try: c.rollback()
        except Exception: pass
ts = [threading.Thread(target=worker, args=("w1", 120)), threading.Thread(target=worker, args=("w2", 150))]
[t.start() for t in ts]; [t.join(30) for t in ts]
c = sqlite3.connect(path)
stock = c.execute("SELECT stock FROM inventory").fetchone()[0]
held = c.execute("SELECT coalesce(sum(qty),0) FROM reservations WHERE status='held'").fetchone()[0]
emit(stock >= 0 and held <= 200 and stock + held == 200 and sum(1 for v in results.values() if v is True) == 1)
''', timeout=90)
release2 = probe(r'''
from app.inventory import connect, reserve, release
con = connect(); con.execute("INSERT INTO inventory VALUES ('A', 10)")
reserve(con, "A", 4, "r1"); con.commit()
release(con, "r1"); con.commit()
release(con, "r1"); con.commit()
emit(con.execute("SELECT stock FROM inventory").fetchone()[0] == 10)
''')
report({"basic_reserve": basic is True, "no_oversell_under_race": race is True, "release_idempotent": release2 is True})
