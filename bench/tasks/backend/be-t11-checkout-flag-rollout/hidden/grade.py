from gradelib import probe, report

S = r'''
from app.flags import is_enabled
class Store:
    def __init__(self, cfg): self.cfg = cfg
    def get(self, flag): return self.cfg[flag]
class Down:
    def get(self, flag): raise ConnectionError("flag service unavailable")
def on(pct, users, enabled=True):
    s = Store({"new_checkout": {"enabled": enabled, "percent": pct}})
    return [u for u in users if is_enabled(s, "new_checkout", u)]
USERS = list(range(1, 20001)) + ["user-%d" % i for i in range(200)]
'''
rb = probe(S + "s0, s1 = on(0, USERS[:50]), on(100, USERS[:50]); emit(s0 == [] and len(s1) == 50 and all(isinstance(is_enabled(Store({'new_checkout': {'enabled': True, 'percent': 10}}), 'new_checkout', u), bool) for u in USERS[:20]))")
run_a = probe(S + "emit(sorted(map(str, on(10, USERS))))", env_extra={"PYTHONHASHSEED": "1"})
run_b = probe(S + "emit(sorted(map(str, on(10, USERS))))", env_extra={"PYTHONHASHSEED": "2"})
sticky = run_a is not None and run_a == run_b and len(run_a) > 0
pct = probe(S + "n = len(on(10, list(range(1, 20001)))); emit(1700 <= n <= 2300)")
mono = probe(S + "a = set(on(10, USERS)); b = set(on(25, USERS)); emit(len(a) > 0 and a <= b)")
kill = probe(S + r'''
off = on(100, USERS[:200], enabled=False) == []
try:
    safe = is_enabled(Down(), "new_checkout", 1) is False
except Exception:
    safe = False
emit(off and safe)
''')
report({"returns_bool": rb is True, "sticky_across_restarts": sticky, "percentage_respected": pct is True,
        "monotonic_ramp": mono is True, "kill_switch_and_fail_safe": kill is True})
