from gradelib import probe, report

S = r'''
from pipeline import daily_report as D
con = D.connect()
con.executemany("INSERT INTO raw_sales VALUES (?, ?)", [("2026-05-02", 100), ("2026-05-03", 200), ("2026-05-03", 300)])
def refused(day):
    try:
        D.build_report(con, day); return False
    except Exception:
        return True
def rep(day): return con.execute("SELECT revenue_cents, n_sales FROM daily_report WHERE day = ?", (day,)).fetchone()
'''
ready = probe(S + r'''
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'success', '2026-05-04T01:00:00')")
D.build_report(con, "2026-05-03"); emit(tuple(rep("2026-05-03")) == (500, 2))
''')
thatday = probe(S + r'''
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'running', '2026-05-04T01:00:00')")
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-02', 'success', '2026-05-04T01:05:00')")
emit(refused("2026-05-03") and rep("2026-05-03") is None)
''')
latest = probe(S + r'''
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'success', '2026-05-04T01:00:00')")
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'running', '2026-05-04T09:00:00')")
emit(refused("2026-05-03"))
''')
failed = probe(S + r'''
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'success', '2026-05-04T01:00:00')")
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'failed', '2026-05-04T09:00:00')")
emit(refused("2026-05-03"))
''')
kept = probe(S + r'''
con.execute("INSERT INTO daily_report VALUES ('2026-05-03', 999, 9)"); con.commit()
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-03', 'running', '2026-05-04T09:00:00')")
con.execute("INSERT INTO ingest_runs VALUES ('2026-05-02', 'success', '2026-05-04T09:05:00')")
refused("2026-05-03")
emit(tuple(rep("2026-05-03")) == (999, 9))
''')
report({"builds_when_ready": ready is True, "checks_that_day": thatday is True, "latest_run_wins": latest is True,
        "failed_day_not_ready": failed is True, "existing_report_kept": kept is True})
