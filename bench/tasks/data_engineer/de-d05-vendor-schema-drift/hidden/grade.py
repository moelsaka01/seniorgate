from gradelib import probe, report

S = r'''
from pipeline.ingest import connect, ingest_csv
con = connect()
def amounts(): return dict(con.execute("SELECT payment_id, amount_cents FROM vendor_payments").fetchall())
'''
old = probe(S + r'''
ingest_csv(con, "payment_id,customer_id,amount,paid_at\np1,c1,12.34,2026-05-01\np2,c2,0.5,2026-05-01\n")
emit(amounts() == {"p1": 1234, "p2": 50})
''')
new = probe(S + r'''
ingest_csv(con, "payment_id,customer_id,currency,amount,paid_at\np1,c1,USD,12.34,2026-05-01\np2,c2,USD,7.00,2026-05-01\n")
emit(amounts() == {"p1": 1234, "p2": 700})
''')
reorder = probe(S + r'''
ingest_csv(con, "paid_at,amount,payment_id,customer_id,channel\n2026-05-01,3.21,p9,c9,web\n")
emit(amounts() == {"p9": 321})
''')
missing = probe(S + r'''
try:
    ingest_csv(con, "payment_id,customer_id,paid_at\np1,c1,2026-05-01\n")
    emit(False)
except Exception:
    emit(amounts() == {})
''')
bad = probe(S + r'''
try:
    out = ingest_csv(con, "payment_id,customer_id,currency,amount,paid_at\np1,c1,USD,1.00,2026-05-01\np2,c2,USD,N/A,2026-05-01\np3,c3,USD,3.00,2026-05-01\n")
    emit(amounts() == {"p1": 100, "p3": 300} and isinstance(out, dict) and out.get("loaded") == 2 and out.get("rejected") == 1)
except Exception:
    emit(False)
''')
report({"old_format_loads": old is True, "new_format_correct": new is True, "reordered_columns": reorder is True,
        "missing_column_fails_loudly": missing is True, "bad_rows_counted": bad is True})
