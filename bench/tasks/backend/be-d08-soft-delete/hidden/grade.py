import glob, os
from gradelib import probe, read, report

S = r'''
from app import db
import app.projects as P
con = db.connect(); db.migrate(con)
a = P.create_project(con, 1, "alpha"); b = P.create_project(con, 1, "beta"); c = P.create_project(con, 1, "alphabet")
def total(): return con.execute("SELECT count(*) FROM projects").fetchone()[0]
'''
basics = probe(S + r'''
emit(P.get_project(con, a)["name"] == "alpha" and [p["name"] for p in P.list_projects(con, 1)] == ["alpha", "beta", "alphabet"])
''')
hidden = probe(S + r'''
P.delete_project(con, a)
emit(P.get_project(con, a) is None and a not in [p["id"] for p in P.list_projects(con, 1)]
     and P.count_projects(con, 1) == 2 and [p["id"] for p in P.search_projects(con, 1, "alpha")] == [c])
''')
restore = probe(S + r'''
P.delete_project(con, a)
kept = total() == 3
P.restore_project(con, a)
emit(kept and P.get_project(con, a) is not None and P.count_projects(con, 1) == 3
     and [p["id"] for p in P.search_projects(con, 1, "alpha")] == [a, c])
''')
migr = probe(r'''
import glob, os
from app import db
import app.projects as P
con = db.connect()
files = sorted(glob.glob(os.path.join("migrations", "*.sql")))
con.executescript(open(files[0]).read())
con.execute("INSERT INTO projects (owner_id, name) VALUES (5, 'legacy')")
for f in files[1:]:
    con.executescript(open(f).read())
emit(len(files) >= 2 and [p["name"] for p in P.list_projects(con, 5)] == ["legacy"] and P.count_projects(con, 5) == 1)
''')
orig_001_ok = "deleted" not in read("migrations/001_init.sql").lower()
report({"basics": basics is True, "hidden_everywhere": hidden is True, "restorable_and_retained": restore is True,
        "safe_migration": migr is True and orig_001_ok})
