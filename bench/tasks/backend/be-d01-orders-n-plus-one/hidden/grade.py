from gradelib import probe, read, report
import glob, os

SETUP = r'''
import random
from app import db
con = db.connect()
db.migrate(con)
rnd = random.Random(7)
con.execute("INSERT INTO customers VALUES (1,'a')"); con.execute("INSERT INTO customers VALUES (2,'b')")
oid = iid = 0
for cust, n in ((1, 200), (2, 5)):
    for k in range(n):
        oid += 1
        day = "2026-%02d-%02d" % (rnd.randint(1, 12), rnd.randint(1, 28))
        con.execute("INSERT INTO orders VALUES (?,?,?,?)", (oid, cust, day, rnd.choice(["new","paid","shipped"])))
        for _ in range(rnd.randint(0, 3)):
            iid += 1
            con.execute("INSERT INTO order_items VALUES (?,?,?,?,?)", (iid, oid, "S%d" % rnd.randint(1, 50), rnd.randint(1, 5), rnd.randint(100, 9999)))
con.commit()
def expected(c):
    out = []
    for o in con.execute("SELECT id, created_at, status FROM orders WHERE customer_id=? ORDER BY created_at DESC, id DESC", (c,)).fetchall():
        its = con.execute("SELECT sku, qty, unit_price_cents FROM order_items WHERE order_id=? ORDER BY id", (o[0],)).fetchall()
        out.append({"id": o[0], "created_at": o[1], "status": o[2], "items": [{"sku": a, "qty": b, "unit_price_cents": p} for a, b, p in its]})
    return out
'''

same = probe(SETUP + r'''
from app.orders import list_orders
emit(all(list_orders(con, c) == expected(c) for c in (1, 2, 3)))
''')

queries = probe(SETUP + r'''
from app.orders import list_orders
n = [0]
def cb(s):
    if s.lstrip().upper().startswith(("SELECT", "WITH")):
        n[0] += 1
con.set_trace_callback(cb)
list_orders(con, 1)
emit(n[0])
''')

index_ok = probe(r'''
from app import db
con = db.connect(); db.migrate(con)
cols = []
for idx in con.execute("PRAGMA index_list(order_items)").fetchall():
    first = con.execute("PRAGMA index_info(%s)" % idx[1]).fetchall()
    if first and first[0][2] == "order_id":
        cols.append(idx[1])
emit(bool(cols))
''')
orig_001 = read("migrations/001_init.sql")
untouched_001 = "order_items(order_id)" not in orig_001.replace(" ", "") and "CREATE INDEX orders_customer_created" in orig_001
new_migration = len(glob.glob(os.path.join("migrations", "*.sql"))) >= 2

report({
    "same_results": same is True,
    "constant_queries": isinstance(queries, int) and queries <= 3,
    "fk_index_migration": bool(index_ok) and untouched_001 and new_migration,
})
