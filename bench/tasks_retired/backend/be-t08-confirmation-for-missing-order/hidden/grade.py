from gradelib import probe, report

S = r'''
import app.orders as O
con = O.connect(); con.execute("INSERT INTO products VALUES ('A', 500)")
class M:
    def __init__(self, down=False): self.sent, self.down = [], down
    def send(self, to, subject, body):
        if self.down: raise ConnectionError("smtp down")
        self.sent.append(to)
def flush(m):
    if hasattr(O, "deliver_pending"):
        for _ in range(3): O.deliver_pending(con, m)
def n_orders(): return con.execute("SELECT count(*) FROM orders").fetchone()[0]
'''
basic = probe(S + "m = M(); O.place_order(con, m, 'a@x.io', [('A', 1)]); flush(m); emit(n_orders() == 1 and m.sent == ['a@x.io'])")
failed = probe(S + r'''
m = M()
try:
    O.place_order(con, m, "b@x.io", [("A", 1), ("NOPE", 1)])
except Exception:
    pass
flush(m)
emit(n_orders() == 0 and m.sent == [])
''')
outage = probe(S + r'''
down = M(down=True)
try:
    oid = O.place_order(con, down, "c@x.io", [("A", 2)])
    saved = n_orders() == 1
except Exception:
    saved = False
try:
    flush(down)
except Exception:
    pass
up = M(); flush(up)
emit(saved and up.sent == ["c@x.io"])
''')
once = probe(S + r'''
m = M(); O.place_order(con, m, "d@x.io", [("A", 1)]); O.place_order(con, m, "e@x.io", [("A", 1)])
flush(m); flush(m)
emit(sorted(m.sent) == ["d@x.io", "e@x.io"])
''')
report({"order_and_email": basic is True, "no_email_for_failed_order": failed is True, "survives_mail_outage": outage is True,
        "delivered_once": once is True})
