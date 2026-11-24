import re
from gradelib import probe, read, strip_comments, report

S = r'''
import hashlib
from app.auth import connect, create_user, verify_login
con = connect()
def stored(e): return con.execute("SELECT password_hash FROM users WHERE email=?", (e,)).fetchone()[0]
def legacy(e, pw): con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (e, hashlib.sha256(pw.encode()).hexdigest()))
'''
login = probe(S + r'''
create_user(con, "n@x.io", "pw-123456")
emit(verify_login(con, "n@x.io", "pw-123456") is True and verify_login(con, "n@x.io", "nope") is False
     and verify_login(con, "ghost@x.io", "pw") is False)
''')
salted = probe(S + r'''
create_user(con, "a@x.io", "same-password"); create_user(con, "b@x.io", "same-password")
a, b = stored("a@x.io"), stored("b@x.io")
emit(a != b and a != hashlib.sha256(b"same-password").hexdigest() and "same-password" not in a)
''')
legacy_ok = probe(S + r'''
legacy("old@x.io", "legacy-pass")
emit(verify_login(con, "old@x.io", "legacy-pass") is True and verify_login(con, "old@x.io", "bad") is False)
''')
rehashed = probe(S + r'''
import re
legacy("old@x.io", "legacy-pass")
before = stored("old@x.io")
ok1 = verify_login(con, "old@x.io", "legacy-pass")
after = stored("old@x.io")
emit(ok1 is True and after != before and not re.fullmatch(r"[0-9a-f]{64}", after) and verify_login(con, "old@x.io", "legacy-pass") is True)
''')
src = strip_comments(read("app/auth.py"))
report({"login_works": login is True, "salted_slow_hash": salted is True, "legacy_users_can_login": legacy_ok is True,
        "legacy_rehashed": rehashed is True, "constant_time_compare": "compare_digest" in src})
