from gradelib import probe, report

S = r'''
from pipeline import publish_orders as P
con = P.connect()
con.executemany("INSERT INTO customers VALUES (?)", [(1,), (2,)])
con.execute("INSERT INTO orders_published VALUES (1, 1, 'placed', 100)"); con.commit()
def stage(rows):
    con.execute("DELETE FROM staging_orders")
    con.executemany("INSERT INTO staging_orders VALUES (?, ?, ?, ?)", rows); con.commit()
def published(): return con.execute("SELECT * FROM orders_published ORDER BY order_id").fetchall()
def blocked(rows):
    stage(rows)
    try:
        P.publish(con); return None
    except P.DataTestError as e:
        return str(e) if published() == [(1, 1, "placed", 100)] else None
    except Exception:
        return None
GOOD = [(10, 1, "placed", 500), (11, 2, "refunded", 0)]
'''
clean = probe(S + "stage(GOOD); P.publish(con); emit(published() == sorted(GOOD))")
keeps = probe(S + "emit(blocked(GOOD + [(10, 2, 'placed', 1)]) is not None and blocked(GOOD + [(12, 1, 'placed', -5)]) is not None)")
every = probe(S + r'''
msg = blocked([(10, 1, "placed", 5), (10, 1, "placed", 5), (11, 1, "lost", 5), (12, 99, "placed", 5), (13, 1, "placed", -1)])
low = (msg or "").lower()
emit(msg is not None and all(w in low for w in ("order_id", "status", "customer_id", "amount_cents")))
''')
nullstatus = probe(S + "emit(blocked(GOOD + [(12, 1, None, 5)]) is not None)")
orphan = probe(S + "emit(blocked(GOOD + [(12, 99, 'placed', 5)]) is not None)")
nullid = probe(S + "emit(blocked(GOOD + [(None, 1, 'placed', 5)]) is not None)")
report({"clean_publish": clean is True, "failure_keeps_previous": keeps is True, "reports_every_failure": every is True,
        "null_status_rejected": nullstatus is True, "orphans_rejected": orphan is True, "null_order_id_rejected": nullid is True})
