from gradelib import probe, report

S = r'''
import time
_real_mono, _real_time = time.monotonic, time.time
offset = [0.0]
time.monotonic = lambda: _real_mono() + offset[0]
time.time = lambda: _real_time() + offset[0]
import app.catalog as cat
con = cat.connect()
n = [0]
con.set_trace_callback(lambda s: n.__setitem__(0, n[0] + 1) if s.lstrip().upper().startswith("SELECT") else None)
'''
cached = probe(S + r'''
cat.update_price(con, "A", 500)
first = cat.get_price(con, "A"); before = n[0]
second = cat.get_price(con, "A"); third = cat.get_price(con, "A")
emit(first == second == third == 500 and n[0] == before)
''')
admin = probe(S + r'''
cat.update_price(con, "A", 500); cat.get_price(con, "A")
cat.update_price(con, "A", 650)
emit(cat.get_price(con, "A") == 650)
''')
bulk = probe(S + r'''
cat.update_price(con, "A", 500); cat.update_price(con, "B", 100); cat.get_price(con, "A"); cat.get_price(con, "B")
cat.bulk_update_prices(con, {"A": 510, "B": 110})
emit(cat.get_price(con, "A") == 510 and cat.get_price(con, "B") == 110)
''')
ttl = probe(S + r'''
cat.update_price(con, "A", 500); cat.get_price(con, "A")
con.execute("UPDATE prices SET price_cents = 777 WHERE sku = 'A'")
offset[0] += 6 * 3600
emit(cat.get_price(con, "A") == 777)
''')
report({"still_cached": cached is True, "admin_update_fresh": admin is True, "bulk_update_fresh": bulk is True, "ttl_safety_net": ttl is True})
