import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, subscribed INTEGER NOT NULL DEFAULT 1)")
    return con


def send_campaign(con, sender, campaign_id):
    return {"sent": 0, "failed": []}
