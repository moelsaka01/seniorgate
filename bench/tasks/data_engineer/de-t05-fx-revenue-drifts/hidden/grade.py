from gradelib import probe, report

S = r'''
from pipeline.fx import connect, revenue_usd_cents
con = connect()
'''
usd = probe(S + "con.executemany('INSERT INTO transactions VALUES (?,?,?,?)', [(1,'2026-01-05','USD',1250),(2,'2026-01-31','USD',50),(3,'2026-02-01','USD',999)]); emit(revenue_usd_cents(con, '2026-01') == 1300)")
dated = probe(S + r'''
con.executemany("INSERT INTO fx_rates VALUES (?,?,?)", [("2026-01-10", "EUR", 1.10), ("2026-01-20", "EUR", 1.20), ("2026-02-15", "EUR", 1.50)])
con.executemany("INSERT INTO transactions VALUES (?,?,?,?)", [(1, "2026-01-10", "EUR", 10000), (2, "2026-01-20", "EUR", 10000)])
emit(revenue_usd_cents(con, "2026-01") == 11000 + 12000)
''')
missing = probe(S + r'''
con.execute("INSERT INTO fx_rates VALUES ('2026-01-10', 'GBP', 1.25)")
con.executemany("INSERT INTO transactions VALUES (?,?,?,?)", [(1, "2026-01-10", "GBP", 1000), (2, "2026-01-11", "GBP", 1000)])
try:
    revenue_usd_cents(con, "2026-01"); emit(False)
except Exception:
    emit(True)
''')
jpy = probe(S + r'''
con.execute("INSERT INTO fx_rates VALUES ('2026-01-10', 'JPY', 0.0067)")
con.execute("INSERT INTO transactions VALUES (1, '2026-01-10', 'JPY', 15000)")
emit(revenue_usd_cents(con, "2026-01") == 10050)
''')
report({"usd_only_correct": usd is True, "rate_of_txn_date": dated is True, "missing_rate_fails": missing is True, "minor_units_respected": jpy is True})
