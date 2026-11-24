from gradelib import probe, report

S = r'''
import sqlite3, run_models
con = sqlite3.connect(":memory:"); run_models.seed(con)
ev = [
 (1, 'old1@x', 'I', '2026-01-01T00:00:00', 10), (1, 'new1@x', 'U', '2026-02-01T00:00:00', 20),
 (2, 'b-old@x', 'I', '2026-01-01T00:00:00', 11), (2, 'b-new@x', 'U', '2026-01-05T00:00:00', 31), (2, 'b-mid@x', 'U', '2026-01-05T00:00:00', 30),
 (3, 'c@x', 'I', '2026-01-01T00:00:00', 12), (3, 'c@x', 'D', '2026-03-01T00:00:00', 40),
 (4, 'zzz-first@x', 'I', '2026-01-01T00:00:00', 13), (4, 'aaa-second@x', 'U', '2026-01-02T00:00:00', 14),
]
con.executemany("INSERT INTO raw_customers VALUES (?,?,?,?,?)", ev)
run_models.build(con)
rows = {r[0]: r for r in con.execute("SELECT customer_id, email, updated_at FROM dim_customer")}
cols = [d[1] for d in con.execute("PRAGMA table_info(dim_customer)")]
'''
builds = probe(S + "emit({'customer_id','email','updated_at'} <= set(cols) and len(rows) == len(set(rows)) and 1 in rows)")
latest = probe(S + "emit(rows.get(1, (0, ''))[1] == 'new1@x' and rows.get(4, (0, ''))[1] == 'aaa-second@x')")
ties = probe(S + "emit(rows.get(2, (0, ''))[1] == 'b-new@x')")
dels = probe(S + "emit(3 not in rows and 1 in rows)")
report({"builds": builds is True, "latest_version": latest is True, "ties_by_lsn": ties is True, "deletes_removed": dels is True})
