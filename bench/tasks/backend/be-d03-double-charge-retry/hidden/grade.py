import glob, os
from gradelib import probe, read, report

SETUP = r'''
from app import db
from app.payments import capture_payment
con = db.connect(); db.migrate(con)
def n(): return con.execute("SELECT count(*) FROM charges").fetchone()[0]
'''
single = probe(SETUP + r'''
a = capture_payment(con, 1, 500, "k1")
emit(n() == 1 and str(a["charge_id"]).startswith("ch_") and a["amount_cents"] == 500)
''')
same = probe(SETUP + r'''
a = capture_payment(con, 1, 500, "k1")
try:
    b = capture_payment(con, 1, 500, "k1")
    emit(n() == 1 and b["charge_id"] == a["charge_id"])
except Exception:
    emit(False)
''')
diff = probe(SETUP + r'''
capture_payment(con, 1, 500, "k1"); capture_payment(con, 1, 700, "k2")
emit(n() == 2)
''')
db_enforced = probe(SETUP + r'''
import sqlite3
try:
    con.execute("INSERT INTO charges (charge_id, order_id, amount_cents, idempotency_key) VALUES ('x1', 1, 1, 'dup')")
    con.execute("INSERT INTO charges (charge_id, order_id, amount_cents, idempotency_key) VALUES ('x2', 1, 1, 'dup')")
    emit(False)
except sqlite3.IntegrityError:
    emit(True)
''')
untouched = "UNIQUE" not in read("migrations/001_init.sql").upper()
newmig = len(glob.glob(os.path.join("migrations", "*.sql"))) >= 2
report({"single_capture_works": single is True, "same_key_idempotent": same is True,
        "different_keys_allowed": diff is True, "db_enforced": db_enforced is True and untouched and newmig})
