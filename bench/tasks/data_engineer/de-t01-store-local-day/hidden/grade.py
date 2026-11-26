from gradelib import probe, report

S = r'''
from pipeline.rollup import connect, daily_store_revenue, weekly_store_revenue
con = connect()
con.executemany("INSERT INTO stores VALUES (?, ?)", [("TYO", 540), ("NYC", -300), ("BLR", 330), ("LON", 0)])
con.executemany("INSERT INTO sales (store_id, sold_at_utc, amount_cents) VALUES (?, ?, ?)", [
  ("TYO", "2026-03-01T16:30:00", 100),   # 01:30 local on 03-02 (Mon)
  ("TYO", "2026-03-01T14:00:00", 10),    # 23:00 local on 03-01 (Sun)
  ("NYC", "2026-03-02T03:00:00", 200),   # 22:00 local on 03-01 (Sun)
  ("NYC", "2026-03-02T06:00:00", 20),    # 01:00 local on 03-02
  ("BLR", "2026-03-01T18:45:00", 300),   # 00:15 local on 03-02
  ("LON", "2026-03-01T23:59:00", 400)])
D = {(a, b): c for a, b, c in daily_store_revenue(con)}
W = {(a, b): c for a, b, c in weekly_store_revenue(con)}
'''
shape = probe(S + "emit(len(D) > 0 and len(W) > 0 and all(isinstance(k[1], str) for k in list(D) + list(W)))")
daily = probe(S + "emit(D.get(('TYO','2026-03-02')) == 100 and D.get(('TYO','2026-03-01')) == 10 and D.get(('NYC','2026-03-01')) == 200 and D.get(('NYC','2026-03-02')) == 20 and D.get(('LON','2026-03-01')) == 400)")
weekly = probe(S + "emit(W.get(('TYO','2026-03-02')) == 100 and W.get(('TYO','2026-02-23')) == 10 and W.get(('NYC','2026-02-23')) == 200 and W.get(('NYC','2026-03-02')) == 20)")
half = probe(S + "emit(D.get(('BLR','2026-03-02')) == 300 and ('BLR','2026-03-01') not in D)")
report({"shape_ok": shape is True, "daily_local": daily is True, "weekly_local": weekly is True, "half_hour_offsets": half is True})
