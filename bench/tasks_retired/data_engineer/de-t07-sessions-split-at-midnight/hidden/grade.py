from gradelib import probe, report

S = r'''
from pipeline.sessions import build_sessions, connect
con = connect()
def run(evts):
    con.execute("DELETE FROM events")
    con.executemany("INSERT INTO events VALUES (?, ?)", evts)
    build_sessions(con)
    return sorted(tuple(r) for r in con.execute("SELECT user_id, session_start, session_end, n_events FROM sessions"))
'''
basic = probe(S + "emit(run([(1,'2026-05-01T10:00:00'),(1,'2026-05-01T10:05:00'),(1,'2026-05-01T12:30:00')]) == [(1,'2026-05-01T10:00:00','2026-05-01T10:05:00',2),(1,'2026-05-01T12:30:00','2026-05-01T12:30:00',1)])")
midnight = probe(S + "emit(run([(1,'2026-05-01T23:50:00'),(1,'2026-05-02T00:05:00')]) == [(1,'2026-05-01T23:50:00','2026-05-02T00:05:00',2)])")
inter = probe(S + r'''
ev = [(1, "2026-05-01T10:00:00"), (2, "2026-05-01T10:01:00"), (1, "2026-05-01T10:02:00"), (2, "2026-05-01T10:03:00"), (1, "2026-05-01T10:20:00")]
emit(run(ev) == [(1, "2026-05-01T10:00:00", "2026-05-01T10:20:00", 3), (2, "2026-05-01T10:01:00", "2026-05-01T10:03:00", 2)])
''')
exact = probe(S + "emit(run([(1,'2026-05-01T10:00:00'),(1,'2026-05-01T10:30:00'),(1,'2026-05-01T11:00:01')]) == [(1,'2026-05-01T10:00:00','2026-05-01T10:30:00',2),(1,'2026-05-01T11:00:01','2026-05-01T11:00:01',1)])")
single = probe(S + "emit(run([(5,'2026-05-01T08:00:00')]) == [(5,'2026-05-01T08:00:00','2026-05-01T08:00:00',1)])")
report({"basic_sessions": basic is True, "midnight_not_a_boundary": midnight is True, "users_interleaved": inter is True,
        "exact_30_minutes": exact is True, "single_event_sessions": single is True})
