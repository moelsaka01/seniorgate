from gradelib import probe, report

S = r'''
from pipeline.backfill import connect, write_partitions
con = connect()
def rows(day, n, units=1): return [{"usage_date": day, "account_id": i, "units": units} for i in range(n)]
def snap(): return sorted(con.execute("SELECT usage_date, account_id, units FROM fact_usage").fetchall())
write_partitions(con, rows("2026-03-01", 3) + rows("2026-04-01", 4) + rows("2026-05-01", 5))
'''
first = probe(S + "emit(len(snap()) == 12)")
others = probe(S + r'''
write_partitions(con, rows("2026-03-01", 2, units=9))
s = snap()
emit(sum(1 for r in s if r[0] == "2026-04-01") == 4 and sum(1 for r in s if r[0] == "2026-05-01") == 5)
''')
replaced = probe(S + r'''
write_partitions(con, rows("2026-03-01", 2, units=9))
write_partitions(con, rows("2026-03-01", 2, units=9))
m = [r for r in snap() if r[0] == "2026-03-01"]
emit(m == [("2026-03-01", 0, 9), ("2026-03-01", 1, 9)])
''')
empty = probe(S + "before = snap(); write_partitions(con, []); emit(snap() == before)")
atomic = probe(S + r'''
before = snap()
bad = rows("2026-03-01", 2) + rows("2026-04-01", 1) + [{"usage_date": "2026-05-01", "account_id": 1, "units": None}]
try:
    write_partitions(con, bad)
except Exception:
    pass
emit(snap() == before)
''')
report({"writes_rows": first is True, "other_partitions_untouched": others is True, "touched_partitions_replaced": replaced is True,
        "empty_input_is_noop": empty is True, "atomic": atomic is True})
