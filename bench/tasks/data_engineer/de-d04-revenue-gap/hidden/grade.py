from gradelib import probe, report

S = r'''
import sqlite3, run_models
con = sqlite3.connect(":memory:"); run_models.seed(con)
con.executemany("INSERT INTO dim_product VALUES (?, ?)", [(1, "books"), (2, "games")])
con.executemany("INSERT INTO order_lines VALUES (?,?,?,?,?)", [
  (1, 1, 2, 1000, 100), (2, 2, 1, 5000, 0), (3, 2, 1, 3000, None), (4, 77, 3, 200, 0), (5, 1, 1, 700, None)])
run_models.build(con)
cols = [d[1] for d in con.execute("PRAGMA table_info(rpt_revenue_by_category)")]
rows = dict(con.execute("SELECT category, revenue_cents FROM rpt_revenue_by_category").fetchall()) if {"category", "revenue_cents"} <= set(cols) else {}
'''
builds = probe(S + "emit({'category','revenue_cents'} <= set(cols) and rows.get('books') is not None)")
recon = probe(S + "emit(sum(v or 0 for v in rows.values()) == 1900 + 5000 + 3000 + 600 + 700)")
unknown = probe(S + "emit(any(k not in ('books', 'games') and k is not None and v == 600 for k, v in rows.items()))")
nulld = probe(S + "emit(rows.get('books') == 2600 and rows.get('games') == 8000)")
report({"builds": builds is True, "reconciles": recon is True, "unknown_bucket": unknown is True, "null_discount_zero": nulld is True})
