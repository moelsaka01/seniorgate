import sqlite3
import time


class RateLimited(Exception):
    def __init__(self, retry_after):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS raw_invoices (id TEXT, amount_cents INTEGER)")
    return con


def extract_all(client, con, sleep=time.sleep):
    """client.get_page(cursor) -> {"items": [{"id", "amount_cents"}], "next": cursor or None}; cursor None = first page."""
    cursor = None
    while True:
        page = client.get_page(cursor)
        for it in page["items"]:
            con.execute("INSERT INTO raw_invoices VALUES (?, ?)", (it["id"], it["amount_cents"]))
        con.commit()
        cursor = page["next"]
        if cursor is None:
            break
