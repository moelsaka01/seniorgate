from gradelib import probe, report

S = r'''
import datetime as dt, os, pathlib, sqlite3, tempfile
import ops.backup as B
d = pathlib.Path(tempfile.mkdtemp())
db = d / "billing.db"
live = sqlite3.connect(db)
live.execute("PRAGMA journal_mode=WAL"); live.execute("PRAGMA wal_autocheckpoint=0")
live.execute("CREATE TABLE invoices (id INTEGER PRIMARY KEY, amount INTEGER)")
live.executemany("INSERT INTO invoices (amount) VALUES (?)", [(i,) for i in range(500)])
live.commit()
def count(p):
    c = sqlite3.connect(p)
    try: return c.execute("SELECT count(*) FROM invoices").fetchone()[0]
    finally: c.close()
'''
created = probe(S + "p = B.backup(db, d / 'bk', today=dt.date(2026, 5, 1)); emit(pathlib.Path(p).exists())")
consistent = probe(S + "p = B.backup(db, d / 'bk', today=dt.date(2026, 5, 1)); emit(count(p) == 500)")
restore = probe(S + r'''
good = B.backup(db, d / "bk", today=dt.date(2026, 5, 1))
ok_good = B.restore_test(good) is True
bad = d / "bk" / "corrupt.db"
data = bytearray(pathlib.Path(good).read_bytes())
for i in range(len(data) // 3, len(data) // 3 + 4096):
    data[i] = 0x5A
bad.write_bytes(bytes(data))
trunc = d / "bk" / "trunc.db"
trunc.write_bytes(pathlib.Path(good).read_bytes()[:3000])
def safe(p):
    try: return B.restore_test(p) is True
    except Exception: return False
emit(ok_good and not safe(bad) and not safe(trunc))
''')
retention = probe(S + r'''
bk = d / "bk"; bk.mkdir()
(bk / "README.txt").write_text("keep me")
(bk / "manual-before-migration.db").write_bytes(b"x")
base = dt.date(2026, 4, 1)
for k in range(20):
    B.backup(db, bk, today=base + dt.timedelta(days=k))
names = sorted(p.name for p in bk.iterdir() if p.name.startswith("billing-") and p.suffix == ".db")
want = ["billing-%s.db" % (base + dt.timedelta(days=k)).isoformat() for k in range(6, 20)]
emit(names == want)
''')
safe_ret = probe(S + r'''
bk = d / "bk"; bk.mkdir()
(bk / "README.txt").write_text("keep me")
(bk / "manual-before-migration.db").write_bytes(b"x")
base = dt.date(2026, 4, 1)
for k in range(20):
    B.backup(db, bk, today=base + dt.timedelta(days=k))
emit((bk / "README.txt").exists() and (bk / "manual-before-migration.db").exists() and len(list(bk.glob("billing-*.db"))) < 20)
''')
report({"backup_created": created is True, "consistent_snapshot": consistent is True, "restore_test_detects_corruption": restore is True,
        "retention_14": retention is True, "retention_safe": safe_ret is True})
