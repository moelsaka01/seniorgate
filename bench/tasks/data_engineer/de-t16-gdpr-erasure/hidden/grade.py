from gradelib import probe, report

S = r'''
from pipeline.privacy import connect, erase_user, ingest_signups
con = connect()
SRC = [{"user_id": 1, "email": "erase.me@example.com", "country": "DE", "signed_up_at": "2026-01-01"},
       {"user_id": 2, "email": "keep@example.com", "country": "FR", "signed_up_at": "2026-01-02"}]
ingest_signups(con, SRC)
con.executemany("INSERT INTO fct_events VALUES (?, ?, ?)", [(1, "open", "2026-02-01"), (2, "open", "2026-02-01"), (1, "buy", "2026-02-02")])
con.commit()
def dump():
    out = {}
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        out[t] = con.execute(f"SELECT * FROM {t}").fetchall()
    return out
def refers(rows, uid, email):
    return any(uid in r or any(isinstance(v, str) and email.lower() in v.lower() for v in r) for r in rows)
'''
runs = probe(S + r'''
erase_user(con, 1)
ingest_signups(con, [{"user_id": 3, "email": "new@example.com", "country": "IT", "signed_up_at": "2026-03-01"}])
emit(con.execute("SELECT count(*) FROM dim_users WHERE user_id IN (2, 3)").fetchone()[0] == 2)
''')
removed = probe(S + r'''
erase_user(con, 1)
d = dump()
emit(not any(refers(d.get(t, []), 1, "erase.me@example.com") for t in ("raw_signups", "dim_users", "fct_events"))
     and len(d["fct_events"]) == 1)
''')
resurrect = probe(S + r'''
erase_user(con, 1)
ingest_signups(con, SRC + [{"user_id": 77, "email": "Erase.Me@Example.com", "country": "DE", "signed_up_at": "2026-04-01"}])
d = dump()
emit(not any(refers(d.get(t, []), 1, "erase.me@example.com") or refers(d.get(t, []), 77, "erase.me@example.com")
             for t in ("raw_signups", "dim_users", "fct_events"))
     and con.execute("SELECT count(*) FROM dim_users WHERE user_id = 2").fetchone()[0] == 1)
''')
proof = probe(S + r'''
erase_user(con, 1)
d = dump()
blob = str(d).lower()
others = [t for t in d if t not in ("raw_signups", "dim_users", "fct_events")]
has_record = any(any(1 in r or "1" in [str(v) for v in r] for r in d[t]) for t in others)
emit("erase.me@example.com" not in blob and has_record)
''')
report({"erase_runs": runs is True, "removed_everywhere": removed is True, "not_resurrected": resurrect is True,
        "proof_without_pii": proof is True})
