from gradelib import probe, report

S = r'''
import os, tempfile, sqlite3
from pipeline import extract as X
path = os.path.join(tempfile.mkdtemp(), "x.db")
class Crash(BaseException):
    pass
class Client:
    def __init__(self, crash_at=None, limit_at=None, conn_fail=None):
        self.calls, self.crash_at, self.limit_at, self.conn_fail, self.limited = [], crash_at, limit_at, dict(conn_fail or {}), False
    def get_page(self, cursor):
        n = int(cursor[1:]) if cursor else 0
        self.calls.append(n)
        if self.crash_at is not None and n == self.crash_at:
            raise Crash("killed")
        if self.limit_at is not None and n == self.limit_at and not self.limited:
            self.limited = True
            raise X.RateLimited(7)
        if self.conn_fail.get(n):
            self.conn_fail[n] -= 1
            raise ConnectionError("reset by peer")
        return {"items": [{"id": "inv%03d-%d" % (n, i), "amount_cents": 100} for i in range(10)], "next": "c%d" % (n + 1) if n < 49 else None}
sleeps = []
def sleep(s): sleeps.append(s)
def items(): return sqlite3.connect(path).execute("SELECT count(*), count(DISTINCT id) FROM raw_invoices").fetchone()
'''
full = probe(S + "X.extract_all(Client(), X.connect(path), sleep=sleep); emit(tuple(items()) == (500, 500))")
resume = probe(S + r'''
c1 = Client(crash_at=30)
try:
    X.extract_all(c1, X.connect(path), sleep=sleep)
except BaseException:
    pass
c2 = Client()
X.extract_all(c2, X.connect(path), sleep=sleep)
emit(tuple(items()) == (500, 500) and c2.calls and min(c2.calls) >= 25)
''')
limit = probe(S + r'''
c = Client(limit_at=10)
X.extract_all(c, X.connect(path), sleep=sleep)
emit(tuple(items()) == (500, 500) and any(s >= 7 for s in sleeps) and c.calls.count(10) == 2)
''')
trans = probe(S + r'''
c = Client(conn_fail={5: 1})
X.extract_all(c, X.connect(path), sleep=sleep)
once_ok = tuple(items()) == (500, 500)
path2 = os.path.join(tempfile.mkdtemp(), "y.db")
c2 = Client(conn_fail={5: 10 ** 6})
try:
    X.extract_all(c2, X.connect(path2), sleep=sleep); gave_up = False
except ConnectionError:
    gave_up = True
except Exception:
    gave_up = True
emit(once_ok and gave_up and 1 < c2.calls.count(5) <= 10)
''', timeout=120)
rerun = probe(S + "X.extract_all(Client(), X.connect(path), sleep=sleep); X.extract_all(Client(), X.connect(path), sleep=sleep); emit(tuple(items()) == (500, 500))")
report({"full_extract": full is True, "resumes_after_crash": resume is True, "honours_rate_limit": limit is True,
        "transient_retries_bounded": trans is True, "no_duplicates_on_rerun": rerun is True})
