from gradelib import probe, report

S = r'''
import sqlite3, run_models
con = sqlite3.connect(":memory:"); run_models.seed(con)
con.executemany("INSERT INTO dim_customer VALUES (?, ?, ?, ?)", [
  (1, "smb", "2026-01-01", 0), (1, "enterprise", "2026-03-01", 1), (2, "smb", "2026-01-01", 1)])
con.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(10, 1, 1000), (11, 2, 300), (12, 99, 700), (13, 98, 50)])
run_models.build(con)
F = con.execute("SELECT order_id, segment FROM a_fct_orders").fetchall()
R = dict(con.execute("SELECT segment, revenue_cents FROM b_rpt_segment_revenue").fetchall())
'''
builds = probe(S + "emit(('11', 'smb') in [(str(a), b) for a, b in F])")
late = probe(S + "seg = {a: b for a, b in F}; emit(12 in seg and 13 in seg and seg[12] is not None and seg[12] not in ('smb', 'enterprise') and seg[12] == seg[13])")
fan = probe(S + "ids = [a for a, b in F]; emit(sorted(ids) == sorted(set(ids)) and dict(F).get(10) == 'enterprise')")
rec = probe(S + "emit(sum(v or 0 for v in R.values()) == 2050 and None not in R)")
report({"builds": builds is True, "late_customers_kept": late is True, "no_fanout": fan is True, "segment_report_reconciles": rec is True})
