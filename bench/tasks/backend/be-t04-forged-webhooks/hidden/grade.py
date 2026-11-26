from gradelib import probe, read, strip_comments, report

S = r'''
import hashlib, hmac, json, time
from app.webhooks import SECRET, connect, handle_webhook
con = connect(); con.execute("INSERT INTO orders (id, status) VALUES (1, 'new')")
def signed(event, ts=None, secret=None):
    body = json.dumps(event).encode()
    ts = str(int(ts if ts is not None else time.time()))
    sig = hmac.new((secret or SECRET).encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    return {"X-PayCo-Timestamp": ts, "X-PayCo-Signature": sig}, body
EV = {"id": "evt_9", "type": "payment.succeeded", "order_id": 1, "amount_cents": 500}
def state(): return tuple(con.execute("SELECT status, paid_cents FROM orders WHERE id = 1").fetchone())
def call(h, b):
    try:
        return handle_webhook(con, h, b)
    except Exception:
        return 500
'''
valid = probe(S + "h, b = signed(EV); s = call(h, b); emit(200 <= int(s) < 300 and state() == ('paid', 500))")
forged = probe(S + r'''
h, b = signed(EV)
cases = [({}, b), ({"X-PayCo-Timestamp": h["X-PayCo-Timestamp"], "X-PayCo-Signature": "0" * 64}, b),
         (h, b.replace(b"500", b"5")), (signed(EV, secret="attacker")[0], b)]
codes = [call(hh, bb) for hh, bb in cases]
emit(all(400 <= int(c) < 500 for c in codes) and state() == ('new', 0))
''')
replay = probe(S + "h, b = signed(EV, ts=time.time() - 3600); s = call(h, b); emit(400 <= int(s) < 500 and state() == ('new', 0))")
idem = probe(S + r'''
h, b = signed(EV); s1 = call(h, b)
h2, b2 = signed(EV); s2 = call(h2, b2)
emit(200 <= int(s1) < 300 and 200 <= int(s2) < 300 and state() == ('paid', 500))
''')
src = strip_comments(read("app/webhooks.py"))
report({"valid_event_processed": valid is True, "forgeries_rejected": forged is True, "replay_rejected": replay is True,
        "retries_idempotent": idem is True, "constant_time_compare": "compare_digest" in src})
