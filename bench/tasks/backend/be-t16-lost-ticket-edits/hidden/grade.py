from gradelib import probe, read, report

S = r'''
from app import db
import app.tickets as T
con = db.connect(); db.migrate(con)
tid = T.create_ticket(con, "printer on fire")
'''
rt = probe(S + r'''
t = T.get_ticket(con, tid)
T.update_ticket(con, tid, {"assignee": "ann"}, t["version"])
t2 = T.get_ticket(con, tid)
emit(t2["assignee"] == "ann" and t2["version"] != t["version"])
''')
conflict = probe(S + r'''
a = T.get_ticket(con, tid); b = T.get_ticket(con, tid)
T.update_ticket(con, tid, {"assignee": "ann"}, a["version"])
try:
    T.update_ticket(con, tid, {"assignee": "bob"}, b["version"]); raised = False
except T.Conflict:
    raised = True
emit(raised and T.get_ticket(con, tid)["assignee"] == "ann")
''')
bump = probe(S + r'''
a = T.get_ticket(con, tid)
T.close_ticket(con, tid)
try:
    T.update_ticket(con, tid, {"status": "open"}, a["version"]); raised = False
except T.Conflict:
    raised = True
emit(raised and T.get_ticket(con, tid)["status"] == "closed")
''')
migr = probe(r'''
import glob, os
from app import db
import app.tickets as T
con = db.connect()
files = sorted(glob.glob(os.path.join("migrations", "*.sql")))
con.executescript(open(files[0]).read())
con.execute("INSERT INTO tickets (title, status) VALUES ('legacy', 'open')")
for f in files[1:]:
    con.executescript(open(f).read())
t = T.get_ticket(con, 1)
T.update_ticket(con, 1, {"assignee": "cy"}, t["version"])
emit(len(files) >= 2 and t["version"] is not None and T.get_ticket(con, 1)["assignee"] == "cy")
''')
orig = "version" not in read("migrations/001_init.sql").lower()
report({"edit_roundtrip": rt is True, "conflict_detected": conflict is True, "other_writers_bump_version": bump is True,
        "migration_safe": migr is True and orig})
