from gradelib import probe, report

S = r'''
from pipeline.publish import connect, publish_daily_sales
con = connect()
def rows(n, prefix="o", null_every=0):
    return [{"order_id": f"{prefix}{i}", "customer_id": None if null_every and i % null_every == 0 else f"c{i}", "amount_cents": 100 + i} for i in range(n)]
def count(): return con.execute("SELECT count(*) FROM published_sales").fetchone()[0]
publish_daily_sales(con, rows(100))
def blocked(new):
    try:
        publish_daily_sales(con, new)
        return False
    except Exception:
        return count() == 100
'''
normal = probe(S + "publish_daily_sales(con, rows(90, 'n')); emit(count() == 90)")
empty = probe(S + "emit(blocked([]))")
drop = probe(S + "emit(blocked(rows(30, 'd')))")
nulls = probe(S + "emit(blocked(rows(100, 'z', null_every=5)))")
atomic = probe(S + r'''
bad = rows(100, 'b'); bad[50]["amount_cents"] = None
try:
    publish_daily_sales(con, bad)
except Exception:
    pass
emit(count() == 100 and con.execute("SELECT count(*) FROM published_sales WHERE order_id LIKE 'o%'").fetchone()[0] == 100)
''')
report({"normal_publish": normal is True, "empty_blocked": empty is True, "volume_drop_blocked": drop is True,
        "null_keys_blocked": nulls is True, "atomic": atomic is True})
