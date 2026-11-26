from gradelib import probe, report

S = r'''
from pipeline.sync import connect, sync_accounts
con = connect()
for i in range(1, 6):
    con.execute("INSERT INTO src_accounts VALUES (?, 'pro', 0, ?)", (i, "2026-05-01T10:0%d:00" % i))
con.commit()
def dim(): return dict(con.execute("SELECT id, plan FROM dim_accounts").fetchall())
'''
init = probe(S + "sync_accounts(con); emit(dim() == {i: 'pro' for i in range(1, 6)})")
upd = probe(S + r'''
sync_accounts(con)
con.execute("UPDATE src_accounts SET plan = 'free', updated_at = '2026-05-02T08:00:00' WHERE id = 2"); con.commit()
sync_accounts(con)
emit(dim().get(2) == "free")
''')
dele = probe(S + r'''
sync_accounts(con)
con.execute("UPDATE src_accounts SET deleted = 1, updated_at = '2026-05-02T08:00:00' WHERE id = 3"); con.commit()
sync_accounts(con)
emit(3 not in dim() and len(dim()) == 4)
''')
same = probe(S + r'''
sync_accounts(con)
con.execute("UPDATE src_accounts SET plan = 'team' WHERE id = 5"); con.commit()
sync_accounts(con)
emit(dim().get(5) == "team")
''')
incr = probe(S + r'''
con.executemany("INSERT INTO src_accounts VALUES (?, 'pro', 0, '2025-01-01T00:00:00')", [(i,) for i in range(100, 40100)])
con.commit()
sync_accounts(con)
con.execute("UPDATE src_accounts SET plan = 'free', updated_at = '2026-06-01T00:00:00' WHERE id = 1"); con.commit()
steps = [0]
def cb():
    steps[0] += 1; return 0
con.set_progress_handler(cb, 1000)
sync_accounts(con)
con.set_progress_handler(None, 0)
emit(dim().get(1) == "free" and steps[0] < 40)
''', timeout=120)
report({"initial_load": init is True, "updates_applied": upd is True, "deletes_propagated": dele is True,
        "same_timestamp_not_missed": same is True, "stays_incremental": incr is True})
