from gradelib import probe, report

S = r'''
import pipeline.daily as P
con = P.connect()
calls = []
fail_on = {"2026-01-06"}
def source(day):
    calls.append(day)
    if day in fail_on:
        raise ConnectionError("source API 502")
    return [{"order_id": f"{day}-{i}", "amount_cents": 100} for i in range(3)]
def days(): return [r[0] for r in con.execute("SELECT DISTINCT order_date FROM fact_orders ORDER BY 1")]
def n(): return con.execute("SELECT count(*) FROM fact_orders").fetchone()[0]
'''
runday = probe(S + "fail_on.clear(); P.run_day(con, '2026-01-01', source); emit(n() == 3)")
full = probe(S + r'''
fail_on.clear()
P.backfill(con, "2026-01-01", "2026-01-10", source)
P.backfill(con, "2026-01-01", "2026-01-10", source)
emit(len(days()) == 10 and n() == 30)
''')
resume = probe(S + r'''
try:
    P.backfill(con, "2026-01-01", "2026-01-10", source)
except Exception:
    pass
first_ok = days() == ["2026-01-0%d" % i for i in range(1, 6)]
fail_on.clear(); calls.clear()
P.backfill(con, "2026-01-01", "2026-01-10", source)
emit(first_ok and len(days()) == 10 and n() == 30 and not any(d <= "2026-01-05" for d in calls))
''')
runs = probe(S + r'''
try:
    P.backfill(con, "2026-01-01", "2026-01-10", source)
except Exception:
    pass
cols = {r[1] for r in con.execute("PRAGMA table_info(job_runs)")}
recs = con.execute("SELECT day, status, rows FROM job_runs").fetchall()
st = {}
for d, s, r in recs: st[d] = (str(s).lower(), r)
ok_days = all(st.get("2026-01-0%d" % i, ("", 0))[1] == 3 for i in range(1, 6))
failed = st.get("2026-01-06", ("", None))[0] not in ("", "success", "succeeded", "ok", "done")
emit({"day", "status", "rows"} <= cols and ok_days and failed)
''')
report({"run_day_ok": runday is True, "full_range_no_dupes": full is True, "resumes_after_failure": resume is True,
        "job_runs_recorded": runs is True})
