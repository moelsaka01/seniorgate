from gradelib import probe, report

S = r'''
import csv, io
from app.export import connect, export_orders_csv
con = connect()
def parse(out): return list(csv.reader(io.StringIO("".join(out))))
'''
content = probe(S + r'''
con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", [(i, 7, "2026-01-%02d" % i, 100 * i, "n%d" % i) for i in range(1, 6)])
con.execute("INSERT INTO orders VALUES (99, 8, '2026-01-01', 1, 'other account')")
rows = parse(export_orders_csv(con, 7))
emit(rows[0] == ["id", "created_at", "total_cents", "note"] and len(rows) == 6 and rows[1] == ["1", "2026-01-01", "100", "n1"])
''')
streams = probe(S + r'''
con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", [(i, 7, "2026-01-01", i, "x") for i in range(1, 30001)])
steps = [0]
def cb():
    steps[0] += 1; return 0
con.set_progress_handler(cb, 1000)
res = export_orders_csv(con, 7)
is_iter = not isinstance(res, (str, bytes, list, tuple)) and iter(res) is res
first = next(res) if is_iter else None
early = steps[0]
rest = "".join(res) if is_iter else ""
total = steps[0]
emit(is_iter and bool(first) and total > 0 and early < 0.25 * total)
''', timeout=120)
esc = probe(S + r'''
notes = ['a, b', 'say "hi"', 'line1\nline2', 'semi;colon']
con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", [(i + 1, 7, "2026-01-01", 1, n) for i, n in enumerate(notes)])
rows = parse(export_orders_csv(con, 7))[1:]
emit([r[3] for r in rows] == notes and all(len(r) == 4 for r in rows))
''')
formula = probe(S + r'''
bad = ['=HYPERLINK("http://evil","x")', '+1+1', '-2+3', '@SUM(A1)']
con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", [(i + 1, 7, "2026-01-01", 1, n) for i, n in enumerate(bad)])
rows = parse(export_orders_csv(con, 7))[1:]
emit(len(rows) == 4 and all(r[3] and r[3][0] not in "=+-@" and r[3].lstrip("'\t ").startswith(b[0]) for r, b in zip(rows, bad)))
''')
report({"content_correct": content is True, "streams": streams is True, "escaping": esc is True, "formula_injection_guarded": formula is True})
