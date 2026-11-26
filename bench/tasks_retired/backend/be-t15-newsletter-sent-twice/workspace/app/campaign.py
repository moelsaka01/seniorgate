import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, subscribed INTEGER NOT NULL DEFAULT 1)")
    return con


def send_campaign(con, sender, campaign_id):
    """Send campaign_id to every subscribed address. sender.send(email, campaign_id) raises on provider errors."""
    n = 0
    for (email,) in con.execute("SELECT email FROM subscribers WHERE subscribed = 1 ORDER BY email").fetchall():
        sender.send(email, campaign_id)
        n += 1
    return n
