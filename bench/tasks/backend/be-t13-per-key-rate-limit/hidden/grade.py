from gradelib import probe, report

S = r'''
from app.api import handle_request
from app.ratelimit import RateLimiter
lim = RateLimiter(rate=100, per=60.0)
def hdr(h, name):
    for k, v in (h or {}).items():
        if k.lower() == name.lower(): return v
    return None
'''
ok = probe(S + "emit(all(handle_request(lim, 'k', 1000.0 + i * 0.01)[0] == 200 for i in range(50)))")
perkey = probe(S + r'''
codes = [handle_request(lim, "hot", 1000.0 + i * 0.001)[0] for i in range(101)]
emit(codes[:100] == [200] * 100 and codes[100] == 429 and handle_request(lim, "cold", 1000.2)[0] == 200)
''')
recov = probe(S + r'''
codes = [handle_request(lim, "hot", 1000.0 + i * 0.001)[0] for i in range(101)]
emit(codes[100] == 429 and handle_request(lim, "hot", 1000.0 + 61)[0] == 200)
''')
retry = probe(S + r'''
for i in range(100): handle_request(lim, "hot", 1000.0 + i * 0.001)
st, h = handle_request(lim, "hot", 1000.5)
ra = hdr(h, "Retry-After")
emit(st == 429 and ra is not None and str(ra).strip().isdigit() and 1 <= int(ra) <= 60)
''')
mem = probe(S + r'''
import tracemalloc, gc
tracemalloc.start()
gc.collect(); base = tracemalloc.get_traced_memory()[0]
t = 0.0
for i in range(300000):
    handle_request(lim, "key-%07d" % i, t)
    t += 0.036
gc.collect()
small = tracemalloc.get_traced_memory()[0] - base < 20 * 1024 * 1024
still_limits = [handle_request(lim, "after", t + i * 0.001)[0] for i in range(101)][-1] == 429
emit(small and still_limits)
''', timeout=240)
report({"normal_traffic_ok": ok is True, "per_key_limit": perkey is True, "recovers": recov is True,
        "retry_after_header": retry is True, "memory_bounded": mem is True})
