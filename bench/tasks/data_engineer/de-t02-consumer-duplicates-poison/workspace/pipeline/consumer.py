import json
import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS payments (message_id TEXT, payment_id TEXT, amount_cents INTEGER)")
    return con


def process_batch(con, messages, commit_offset):
    """messages: [{"offset": int, "message_id": str, "value": str (JSON)}]. commit_offset(n) acknowledges up to n."""
    for m in messages:
        v = json.loads(m["value"])
        con.execute("INSERT INTO payments VALUES (?, ?, ?)", (m["message_id"], v["payment_id"], int(v["amount_cents"])))
    if messages:
        commit_offset(messages[-1]["offset"])
    con.commit()
