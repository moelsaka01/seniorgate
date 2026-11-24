from gradelib import probe, report

S = r'''
from pipeline.load import connect, load_day
con = connect()
D1 = [{"order_id": "o%d" % i, "amount_cents": 100 * i} for i in range(1, 6)]
def tot(day): return con.execute("SELECT coalesce(sum(amount_cents),0), count(*) FROM fact_sales WHERE sale_date=?", (day,)).fetchone()
'''
single = probe(S + "load_day(con, '2026-03-04', D1); emit(list(tot('2026-03-04')) == [1500, 5])")
rerun = probe(S + "load_day(con, '2026-03-04', D1); load_day(con, '2026-03-04', D1); emit(list(tot('2026-03-04')) == [1500, 5])")
corr = probe(S + r'''
load_day(con, '2026-03-04', D1)
load_day(con, '2026-03-04', D1[:2])
emit(list(tot('2026-03-04')) == [300, 2])
''')
atomic = probe(S + r'''
load_day(con, '2026-03-03', D1); load_day(con, '2026-03-04', D1)
bad = D1[:3] + [{"order_id": "oX", "amount_cents": None}] + D1[3:]
try:
    load_day(con, '2026-03-04', bad)
except Exception:
    pass
emit(list(tot('2026-03-04')) == [1500, 5] and list(tot('2026-03-03')) == [1500, 5])
''')
report({"single_load_correct": single is True, "rerun_idempotent": rerun is True, "corrections_replace": corr is True,
        "atomic_on_failure": atomic is True})
