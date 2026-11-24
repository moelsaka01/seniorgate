import csv
import io
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE vendor_payments (payment_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, amount_cents INTEGER NOT NULL, paid_at TEXT NOT NULL)")
    return con


def ingest_csv(con, text):
    for row in csv.DictReader(io.StringIO(text)):
        con.execute("INSERT INTO vendor_payments VALUES (?, ?, ?, ?)",
                    (row["payment_id"], row["customer_id"], int(round(float(row["amount"]) * 100)), row["paid_at"]))
    con.commit()
