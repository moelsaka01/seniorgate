from gradelib import probe, report

S = r'''
import pipeline.dim as D
con = D.connect()
D.apply_snapshot(con, [{"customer_id": "c1", "region": "EU"}, {"customer_id": "c2", "region": "US"}, {"customer_id": "c3", "region": "US"}], "2026-01-01")
D.apply_snapshot(con, [{"customer_id": "c1", "region": "APAC"}, {"customer_id": "c2", "region": "US"}], "2026-01-05")
def hist(c):
    return con.execute("SELECT region, valid_from, valid_to, is_current FROM dim_customer_history WHERE customer_id=? ORDER BY valid_from", (c,)).fetchall()
'''
cur = probe(S + "emit(dict(con.execute('SELECT customer_id, region FROM dim_customer').fetchall()) == {'c1': 'APAC', 'c2': 'US'})")
versions = probe(S + r'''
h1 = [tuple(r) for r in hist("c1")]
emit(h1 == [("EU", "2026-01-01", "2026-01-05", 0), ("APAC", "2026-01-05", None, 1)] and len(hist("c2")) == 1)
''')
idem = probe(S + r'''
D.apply_snapshot(con, [{"customer_id": "c1", "region": "APAC"}, {"customer_id": "c2", "region": "US"}], "2026-01-05")
D.apply_snapshot(con, [{"customer_id": "c1", "region": "APAC"}, {"customer_id": "c2", "region": "US"}], "2026-01-06")
emit(len(hist("c1")) == 2 and len(hist("c2")) == 1)
''')
pit = probe(S + r'''
emit(D.region_at(con, "c1", "2026-01-03") == "EU" and D.region_at(con, "c1", "2026-01-05") == "APAC"
     and D.region_at(con, "c1", "2026-02-01") == "APAC" and D.region_at(con, "c1", "2025-12-31") is None)
''')
absent = probe(S + r'''
h3 = [tuple(r) for r in hist("c3")]
emit(len(h3) == 1 and h3[0][2] == "2026-01-05" and not h3[0][3])
''')
report({"current_dim_ok": cur is True, "versions_correct": versions is True, "idempotent_unchanged": idem is True,
        "point_in_time": pit is True, "absent_customer_closed": absent is True})
