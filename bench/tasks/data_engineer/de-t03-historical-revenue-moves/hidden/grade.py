from gradelib import probe, report

S = r'''
import sqlite3, run_models
con = sqlite3.connect(":memory:"); run_models.seed(con)
con.execute("INSERT INTO product_prices VALUES (1, 700)")
con.executemany("INSERT INTO price_history VALUES (?, ?, ?, ?)", [
  (1, 500, "2026-01-01T00:00:00", "2026-03-01T00:00:00"), (1, 700, "2026-03-01T00:00:00", None)])
con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", [
  (10, 1, 2, "2026-02-01T10:00:00"), (11, 1, 1, "2026-03-01T00:00:00"), (12, 1, 1, "2026-04-01T09:00:00"),
  (13, 1, 1, "2025-12-31T23:00:00")])
run_models.build(con)
cols = [d[1] for d in con.execute("PRAGMA table_info(fct_order_revenue)")]
rows = con.execute("SELECT order_id, revenue_cents FROM fct_order_revenue").fetchall()
R = {}
for k, v in rows: R.setdefault(k, []).append(v)
'''
shape = probe(S + "emit({'order_id','product_id','ordered_at','revenue_cents'} <= set(cols) and all(len(v) == 1 for v in R.values()) and 10 in R)")
hist = probe(S + "emit(R.get(10) == [1000] and R.get(12) == [700])")
boundary = probe(S + "emit(R.get(11) == [700])")
kept = probe(S + "emit(R.get(13) == [None])")
report({"builds_one_row_per_order": shape is True, "historical_price": hist is True, "boundary_correct": boundary is True,
        "no_orders_dropped": kept is True})
