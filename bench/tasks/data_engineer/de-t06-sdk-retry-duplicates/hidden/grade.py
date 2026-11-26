from gradelib import probe, report

S = r'''
from pipeline.events import connect, load_batch
con = connect()
def ev(i): return {"event_id": "e%d" % i, "user_id": i % 7, "event_time": "2026-05-01T10:00:00", "name": "open"}
def n(): return con.execute("SELECT count(*) FROM fct_events").fetchone()[0]
'''
loads = probe(S + "load_batch(con, [ev(1), ev(2)]); emit(n() == 2)")
cross = probe(S + "load_batch(con, [ev(1), ev(2)]); load_batch(con, [ev(2), ev(3)]); emit(n() == 3)")
within = probe(S + "load_batch(con, [ev(1), ev(1), ev(2)]); emit(n() == 2)")
scales = probe(S + r'''
load_batch(con, [ev(i) for i in range(60000)])
steps = [0]
def cb():
    steps[0] += 1; return 0
con.set_progress_handler(cb, 1000)
load_batch(con, [ev(59999), ev(70000), ev(70001)])
con.set_progress_handler(None, 0)
emit(n() == 60002 and steps[0] < 60)
''', timeout=180)
report({"loads_new_events": loads is True, "cross_batch_dedupe": cross is True, "within_batch_dedupe": within is True, "scales": scales is True})
