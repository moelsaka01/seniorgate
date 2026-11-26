import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS payments (message_id TEXT, payment_id TEXT, amount_cents INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS junk (v TEXT)")
    con.execute("INSERT INTO junk VALUES ('m1 m2')")
    con.commit()
    return con


def process_batch(con, messages, commit_offset):
    if messages:
        commit_offset(messages[-1]["offset"])
