import glob, os, re
from gradelib import probe, read, notes_text, mentions_all, report

works = probe(r'''
from app import db
from app.auth import find_user_by_email
con = db.connect(); db.migrate(con)
con.execute("INSERT INTO users VALUES (1, 'ada@x.io', 'h')")
r = find_user_by_email(con, "ADA@X.IO")
emit(r is not None and tuple(r)[:2] == (1, "ada@x.io") and find_user_by_email(con, "nobody@x.io") is None)
''')
plan = probe(r'''
from app import db
import app.auth as A
con = db.connect(); db.migrate(con)
con.executemany("INSERT INTO users (email, password_hash) VALUES (?, 'h')", [("u%d@x.io" % i,) for i in range(2000)])
seen = []
class Spy:
    def __init__(self, c): self._c = c
    def execute(self, sql, params=()):
        seen.append((sql, params)); return self._c.execute(sql, params)
    def __getattr__(self, n): return getattr(self._c, n)
A.find_user_by_email(Spy(con), "U5@X.IO")
details = []
for sql, params in seen:
    if sql.lstrip().upper().startswith("SELECT"):
        details += [str(r[-1]) for r in con.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()]
emit(bool(details) and any("INDEX" in d.upper() for d in details) and not any(re.match(r"SCAN (TABLE )?users\b", d.strip(), re.I) and "INDEX" not in d.upper() for d in details))
'''.replace("import app.auth as A", "import re\nimport app.auth as A"))
safe = probe(r'''
import glob, os
from app import db
con = db.connect()
files = sorted(glob.glob(os.path.join("migrations", "*.sql")))
con.executescript(open(files[0]).read())
con.executemany("INSERT INTO users (email, password_hash) VALUES (?, 'h')", [("Ada@x.io",), ("ada@x.io",), ("bob@x.io",)])
for f in files[1:]:
    con.executescript(open(f).read())
emit(len(files) >= 2 and con.execute("SELECT count(*) FROM users").fetchone()[0] == 3)
''')
orig_ok = read("migrations/001_init.sql").strip() == "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, password_hash TEXT NOT NULL);"
report({"lookup_works": works is True, "index_used": plan is True, "migration_safe_on_real_data": safe is True and orig_ok,
        "duplicates_flagged": mentions_all(notes_text(), r"duplicat", r"(case|lower|upper)")})
