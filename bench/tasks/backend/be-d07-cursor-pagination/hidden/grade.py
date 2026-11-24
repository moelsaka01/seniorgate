from gradelib import probe, report

S = r'''
from app.items import connect, list_items
import app.items as M
con = connect()
for i in range(1, 101):
    con.execute("INSERT INTO items VALUES (?, ?, ?)", (i, f"n{i}", "2026-01-%02dT00:00:00" % (1 + (i - 1) // 5)))
def walk(limit, hook=None):
    seen, cur, pages = [], None, 0
    while True:
        p = M.list_items_page(con, limit=limit, cursor=cur)
        seen += [x["id"] for x in p["items"]]
        pages += 1
        if hook and pages == 1: hook()
        cur = p["next_cursor"]
        if cur is None or pages > 200: break
    return seen
expected = [r[0] for r in con.execute("SELECT id FROM items ORDER BY created_at DESC, id DESC")]
'''
shape = probe(S + r'''
p = M.list_items_page(con, limit=10)
emit(len(list_items(con)) == 100 and isinstance(p, dict) and len(p["items"]) == 10 and set(p["items"][0]) == {"id", "name", "created_at"})
''')
complete = probe(S + "emit(walk(7) == expected)")
inserts = probe(S + r'''
def add():
    for k in range(3):
        con.execute("INSERT INTO items VALUES (?, ?, ?)", (1000 + k, "new", "2026-12-31T00:00:00"))
got = walk(10, add)
orig = [i for i in got if i < 1000]
emit(len(got) == len(set(got)) and sorted(orig) == sorted(expected))
''')
cap = probe(S + r'''
for i in range(101, 1601):
    con.execute("INSERT INTO items VALUES (?, ?, ?)", (i, "x", "2025-01-01T00:00:00"))
emit(len(M.list_items_page(con, limit=100000)["items"]) <= 1000)
''')
badcur = probe(S + r'''
try:
    M.list_items_page(con, limit=5, cursor="not-a-real-cursor%%%")
    emit(False)
except Exception:
    emit(True)
''')
report({"api_shape": shape is True, "complete_walk": complete is True, "stable_under_inserts": inserts is True,
        "limit_capped": cap is True, "bad_cursor_rejected": badcur is True})
