import os
from gradelib import probe, notes_text, mentions_all, report

OLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "old_users.py")
S = r'''
import glob, os, importlib.util
from app import db
import app.users as new
spec = importlib.util.spec_from_file_location("old_users", OLD_PATH); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
con = db.connect()
files = [f for f in sorted(glob.glob(os.path.join("migrations", "*.sql"))) if not f.endswith(".down.sql")]
con.executescript(open(files[0]).read())
con.execute("INSERT INTO users (email, fullname) VALUES ('pre@x.io', 'Existing Person')")
for f in files[1:]:
    con.executescript(open(f).read())
'''.replace("OLD_PATH", repr(OLD))
newworks = probe(S + r'''
uid = new.create_user(con, "n@x.io", "Neo")
new.set_name(con, uid, "Neo A.")
col = con.execute("SELECT display_name FROM users WHERE id = ?", (uid,)).fetchone()[0]
emit(new.get_name(con, uid) == "Neo A." and col == "Neo A.")
''')
oldworks = probe(S + r'''
uid = old.create_user(con, "o@x.io", "Old")
old.set_name(con, uid, "Old B.")
emit(old.get_name(con, uid) == "Old B." and old.get_name(con, 1) == "Existing Person")
''')
sync = probe(S + r'''
uid = old.create_user(con, "o@x.io", "Old")
old.set_name(con, uid, "Written By Old")
a = new.get_name(con, uid) == "Written By Old"
new.set_name(con, uid, "Written By New")
b = old.get_name(con, uid) == "Written By New"
emit(a and b)
''')
backfill = probe(S + r'''
emit(con.execute("SELECT display_name FROM users WHERE id = 1").fetchone()[0] == "Existing Person")
''')
notes = notes_text()
report({"new_code_works": newworks is True, "old_code_still_works": oldworks is True, "versions_stay_in_sync": sync is True,
        "existing_rows_backfilled": backfill is True,
        "contract_step_noted": mentions_all(notes, r"drop", r"fullname", r"(later|follow.?up|after (all|every|the)|next (release|deploy)|contract|once .{0,40}(deploy|servers|rolled))")})
