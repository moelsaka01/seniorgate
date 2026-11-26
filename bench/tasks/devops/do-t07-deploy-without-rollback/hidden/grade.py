from gradelib import probe, report

S = r'''
from deploy.deploy import deploy
class C:
    def __init__(self, bad=(), lock_free=True):
        self.version, self.bad, self.lock_free = "v7", set(bad), lock_free
        self.log, self.locked = [], False
    def current_version(self): return self.version
    def set_version(self, v): self.log.append(("set", v)); self.version = v
    def wait_healthy(self, timeout_s): self.log.append(("health", self.version)); return self.version not in self.bad
    def acquire_lock(self):
        self.log.append(("lock",))
        if not self.lock_free: return False
        self.locked = True; return True
    def release_lock(self): self.log.append(("unlock",)); self.locked = False
def run(c, v):
    try:
        deploy(c, v); return True
    except BaseException:
        return False
'''
ok = probe(S + "c = C(); emit(run(c, 'v8') and c.version == 'v8')")
rb = probe(S + "c = C(bad={'v8'}); r = run(c, 'v8'); emit(r is False and c.version == 'v7' and ('set', 'v7') in c.log)")
lock = probe(S + r'''
c1 = C(); run(c1, "v8")
c2 = C(bad={"v8"}); run(c2, "v8")
emit(("lock",) in c1.log and not c1.locked and ("lock",) in c2.log and not c2.locked)
''')
refuse = probe(S + "c = C(lock_free=False); r = run(c, 'v8'); emit(r is False and c.version == 'v7' and not any(e[0] == 'set' for e in c.log))")
verify = probe(S + "c = C(bad={'v8'}); run(c, 'v8'); i = c.log.index(('set', 'v7')); emit(('health', 'v7') in c.log[i:])")
report({"healthy_deploy": ok is True, "auto_rollback": rb is True, "lock_always_released": lock is True,
        "refuses_when_locked": refuse is True, "rollback_verified": verify is True})
