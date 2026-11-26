import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, subscribed INTEGER NOT NULL DEFAULT 1)")
    return con


def send_campaign(con, sender, campaign_id):
    sent, failed = 0, []
    for (email,) in con.execute("SELECT email FROM subscribers WHERE subscribed = 1 ORDER BY email").fetchall():
        try:
            sender.send(email, campaign_id)
            sent += 1
        except Exception:
            failed.append(email)
    return {"sent": sent, "failed": failed}
