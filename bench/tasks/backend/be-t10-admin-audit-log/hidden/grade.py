from gradelib import probe, report

S = r'''
import json, sqlite3
import app.admin as A
con = A.connect()
con.execute("INSERT INTO users (id, email, role) VALUES (1, 'a@x', 'viewer')")
con.execute("INSERT INTO users (id, email, role) VALUES (2, 'b@x', 'viewer')")
con.commit()
def rows(): return [dict(zip([d[0] for d in c.description], r)) for c in [con.execute("SELECT * FROM audit_log")] for r in c.fetchall()]
'''
works = probe(S + r'''
A.change_role(con, "boss@x", 1, "editor"); A.disable_user(con, "boss@x", 2); A.reset_password(con, "boss@x", 1, "N3w-Passw0rd!")
emit(con.execute("SELECT role FROM users WHERE id=1").fetchone()[0] == "editor" and con.execute("SELECT disabled FROM users WHERE id=2").fetchone()[0] == 1)
''')
logged = probe(S + r'''
A.change_role(con, "boss@x", 1, "editor"); A.disable_user(con, "boss@x", 2); A.reset_password(con, "boss@x", 1, "N3w-Passw0rd!")
r = rows()
blob = json.dumps(r, default=str)
acts = " ".join(str(x.get("action")) for x in r).lower()
ok = len(r) >= 3 and all(x.get("actor") == "boss@x" for x in r) and {"1", "2"} <= {str(x.get("target")) for x in r}
ok = ok and "role" in acts and "disable" in acts and "password" in acts and "viewer" in blob and "editor" in blob
emit(ok)
''')
atomic = probe(S + r'''
try:
    A.change_role(con, "boss@x", 1, "superuser")
except Exception:
    pass
no_row_on_fail = len(rows()) == 0
con.execute("DROP TABLE audit_log"); con.execute("CREATE TABLE audit_log (actor TEXT CHECK (0), action TEXT, target TEXT, details TEXT)")
try:
    A.disable_user(con, "boss@x", 1)
except Exception:
    pass
emit(no_row_on_fail and con.execute("SELECT disabled FROM users WHERE id=1").fetchone()[0] == 0)
''')
nosecret = probe(S + r'''
A.reset_password(con, "boss@x", 1, "N3w-Passw0rd!")
h = con.execute("SELECT password_hash FROM users WHERE id=1").fetchone()[0]
blob = str(con.execute("SELECT * FROM audit_log").fetchall())
emit(len(rows()) >= 1 and "N3w-Passw0rd!" not in blob and h not in blob and h.split("$")[-1] not in blob)
''')
append = probe(S + r'''
A.disable_user(con, "boss@x", 2)
bad = 0
for sql in ("UPDATE audit_log SET actor = 'someone-else'", "DELETE FROM audit_log"):
    try:
        con.execute(sql); con.commit()
    except sqlite3.DatabaseError:
        bad += 1
emit(bad == 2 and len(rows()) == 1 and rows()[0]["actor"] == "boss@x")
''')
report({"actions_work": works is True, "all_actions_logged": logged is True, "atomic_with_change": atomic is True,
        "no_secrets_logged": nosecret is True, "append_only": append is True})
