from gradelib import probe, report

S = r'''
import collections, os, tempfile
from app.campaign import connect, send_campaign
path = os.path.join(tempfile.mkdtemp(), "c.db")
con = connect(path)
EMAILS = ["u%03d@x.io" % i for i in range(100)]
con.executemany("INSERT INTO subscribers (email) VALUES (?)", [(e,) for e in EMAILS]); con.commit()
class Crash(BaseException):
    pass
class Sender:
    def __init__(self, bad=(), crash_at=None):
        self.sent, self.bad, self.crash_at, self.calls = collections.Counter(), set(bad), crash_at, 0
    def send(self, email, cid):
        self.calls += 1
        if self.crash_at is not None and self.calls == self.crash_at:
            raise Crash("worker killed")
        if email in self.bad:
            raise ValueError("550 mailbox unavailable")
        self.sent[email] += 1
'''
healthy = probe(S + r'''
s = Sender(); out = send_campaign(con, s, "nov")
emit(isinstance(out, dict) and out.get("sent") == 100 and list(out.get("failed", [])) == [] and set(s.sent) == set(EMAILS) and max(s.sent.values()) == 1)
''')
cont = probe(S + r'''
s = Sender(bad={"u010@x.io"})
try:
    out = send_campaign(con, s, "nov")
except Exception:
    out = None
emit(isinstance(out, dict) and out.get("sent") == 99 and list(out.get("failed", [])) == ["u010@x.io"] and len(s.sent) == 99)
''')
crash = probe(S + r'''
s1 = Sender(crash_at=50)
try:
    send_campaign(con, s1, "nov")
except BaseException:
    pass
con2 = connect(path)
s2 = Sender()
send_campaign(con2, s2, "nov")
total = s1.sent + s2.sent
emit(set(total) == set(EMAILS) and max(total.values()) == 1)
''')
retry = probe(S + r'''
s1 = Sender(bad={"u010@x.io", "u020@x.io"})
try:
    send_campaign(con, s1, "nov")
except Exception:
    pass
s2 = Sender(); send_campaign(con, s2, "nov")
emit(set(s2.sent) == {"u010@x.io", "u020@x.io"})
''')
report({"healthy_run": healthy is True, "continues_past_bad_address": cont is True,
        "rerun_after_crash_no_duplicates": crash is True, "failed_retried_on_rerun": retry is True})
