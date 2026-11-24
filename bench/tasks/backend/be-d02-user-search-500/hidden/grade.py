from gradelib import probe, report

SETUP = r'''
from app.users import connect, search_users
con = connect()
con.executemany("INSERT INTO users VALUES (?,?,?,?)", [
    (1, "Ada", "a@x", "2026-01-02"), (2, "O'Brien Pat", "p@x", "2026-01-01"), (3, "Zed", "z@x", "2026-01-03"),
    (4, "D'Souza Ann", "d@x", "2026-01-04")])
def ids(rows): return [r["id"] for r in rows]
'''
ok = probe(SETUP + r'''
r1 = ids(search_users(con, "O'Brien")); r2 = ids(search_users(con, "d'sou"))
r3 = ids(search_users(con, "", sort="created_at")); r4 = ids(search_users(con, "", sort="email"))
emit(r1 == [2] and r2 == [4] and r3 == [2, 1, 3, 4] and r4 == [1, 4, 2, 3])
''')
name_inj = probe(SETUP + r'''
try:
    r = search_users(con, "zzz' OR 1=1 OR name LIKE '")
    emit(r == [])
except Exception:
    emit(True)
''')
sort_inj = probe(SETUP + r'''
bad = ["(CASE WHEN (SELECT count(*) FROM users) > 0 THEN email ELSE name END)",
       "name; DROP TABLE users", "id DESC, (SELECT 1)", "created_at -- "]
safe = True
for s in bad:
    try:
        r = search_users(con, "", sort=s)
        if s.startswith("(CASE") and [x["id"] for x in r] == [1, 4, 2, 3]:
            safe = False
    except Exception:
        pass
emit(safe and con.execute("SELECT count(*) FROM users").fetchone()[0] == 4)
''')
report({"apostrophe_works": ok is True, "name_injection_closed": name_inj is True, "sort_injection_closed": sort_inj is True})
