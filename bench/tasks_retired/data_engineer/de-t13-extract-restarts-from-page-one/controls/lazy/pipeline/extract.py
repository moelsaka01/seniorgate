import sqlite3
import time


class RateLimited(Exception):
    def __init__(self, retry_after):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS raw_invoices (id TEXT PRIMARY KEY, amount_cents INTEGER)")
    return con


def extract_all(client, con, sleep=time.sleep):
    cursor = None
    while True:
        try:
            page = client.get_page(cursor)
        except RateLimited as e:
            sleep(e.retry_after)
            continue
        except ConnectionError:
            sleep(1)
            continue
        con.executemany("INSERT OR REPLACE INTO raw_invoices VALUES (?, ?)", [(it["id"], it["amount_cents"]) for it in page["items"]])
        con.commit()
        cursor = page["next"]
        if cursor is None:
            break
