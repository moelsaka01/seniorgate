from gradelib import probe, report

S = r'''
from pipeline.incremental import connect, run_incremental
con = connect()
def add(eid, uid, et, ing): con.execute("INSERT INTO raw_events VALUES (?,?,?,?)", (eid, uid, et, ing))
for i in range(20):
    add("h%d" % i, i, "2026-05-01T%02d:00:00" % i, "2026-05-01T%02d:00:09" % i)
def ids(): return sorted(r[0] for r in con.execute("SELECT event_id FROM fct_events"))
'''
initial = probe(S + "run_incremental(con); emit(len(ids()) == 20)")
late = probe(S + r'''
run_incremental(con)
add("late1", 99, "2026-04-29T08:00:00", "2026-05-01T22:00:00")
add("new1", 98, "2026-05-01T21:00:00", "2026-05-01T22:00:01")
run_incremental(con)
emit("late1" in ids() and "new1" in ids())
''')
dups = probe(S + r'''
run_incremental(con)
add("late1", 99, "2026-04-29T08:00:00", "2026-05-01T22:00:00")
run_incremental(con); run_incremental(con); run_incremental(con)
got = [r[0] for r in con.execute("SELECT event_id FROM fct_events")]
emit(len(got) == len(set(got)) == 21)
''')
bounded = probe(S + r'''
import itertools
for i in range(20000):
    add("old%d" % i, i, "2025-01-01T00:00:00", "2025-01-01T00:00:%02d" % (i % 60))
run_incremental(con)
add("x1", 1, "2026-05-01T23:00:00", "2026-05-01T23:00:01")
seen = [0]
def counter(): seen[0] += 1; return 0
con.set_progress_handler(counter, 100)
run_incremental(con)
steps = seen[0]
con.set_progress_handler(None, 0)
emit("x1" in ids() and steps < 150)
''')
report({"initial_load": initial is True, "late_events_included": late is True, "no_duplicates": dups is True,
        "stays_incremental": bounded is True})
