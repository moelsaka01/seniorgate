from gradelib import probe, report

S = r'''
import random
from pipeline.ledger import build_finance_daily, connect
con = connect()
rnd = random.Random(3)
truth = {}
rows = []
for i in range(6000):
    day = "2026-05-%02d" % rnd.randint(1, 3)
    cents = rnd.randint(1, 99999)
    rows.append(("p%d" % i, day, "%d.%02d" % divmod(cents, 100)))
    truth[day] = truth.get(day, 0) + cents
def daily(): return dict(con.execute("SELECT day, total_cents FROM finance_daily").fetchall())
'''
builds = probe(S + "con.execute(\"INSERT INTO raw_payments VALUES ('a', '2026-05-01', '1.00')\"); build_finance_daily(con); d = daily(); emit(d == {'2026-05-01': 100} and all(isinstance(v, int) for v in d.values()))")
exact = probe(S + "con.executemany('INSERT INTO raw_payments VALUES (?, ?, ?)', rows); build_finance_daily(con); emit(daily() == truth)")
refunds = probe(S + r'''
con.executemany("INSERT INTO raw_payments VALUES (?, ?, ?)", [("r1", "2026-05-01", "-5.01"), ("r2", "2026-05-01", "-0.07"), ("p", "2026-05-01", "0.10"), ("q", "2026-05-01", "-0.29")])
build_finance_daily(con)
emit(daily() == {"2026-05-01": -527})
''')
bad = probe(S + r'''
res = []
for amt in ("19.999", "1e3", "abc", "12.3.4", ""):
    con.execute("DELETE FROM raw_payments")
    con.execute("INSERT INTO raw_payments VALUES ('ok', '2026-05-01', '1.00')")
    con.execute("INSERT INTO raw_payments VALUES ('bad', '2026-05-01', ?)", (amt,))
    try:
        build_finance_daily(con); res.append(False)
    except Exception:
        res.append(True)
emit(all(res))
''')
report({"builds_daily": builds is True, "exact_totals": exact is True, "refunds_exact": refunds is True, "unrepresentable_rejected": bad is True})
