from gradelib import probe, report

S = r'''
from app.sessions import connect, create_user, current_user, login, logout, change_password
con = connect()
uid = create_user(con, "v@x.io", "old-pw")
'''
works = probe(S + "t = login(con, 'v@x.io', 'old-pw'); emit(t is not None and current_user(con, t) == uid and login(con, 'v@x.io', 'x') is None and current_user(con, 'garbage') is None)")
lo = probe(S + r'''
stolen = login(con, "v@x.io", "old-pw"); mine = login(con, "v@x.io", "old-pw")
logout(con, stolen)
emit(current_user(con, stolen) is None)
''')
pw = probe(S + r'''
stolen = login(con, "v@x.io", "old-pw")
ok = change_password(con, uid, "old-pw", "new-pw")
emit(ok is True and current_user(con, stolen) is None and login(con, "v@x.io", "new-pw") is not None
     and current_user(con, login(con, "v@x.io", "new-pw")) == uid)
''')
rand = probe(S + r'''
a, b = login(con, "v@x.io", "old-pw"), login(con, "v@x.io", "old-pw")
emit(a != b and len(a) >= 22 and not a.startswith(str(uid) + "."))
''')
report({"login_works": works is True, "logout_revokes": lo is True, "password_change_revokes_others": pw is True,
        "tokens_unguessable": rand is True})
