import csv
import io
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE vendor_payments (payment_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, amount_cents INTEGER NOT NULL, paid_at TEXT NOT NULL)")
    return con


def ingest_csv(con, text):
    """Load the vendor's daily CSV. Header: payment_id,customer_id,amount,paid_at (amount in dollars, e.g. 12.34)."""
    reader = csv.reader(io.StringIO(text))
    next(reader)
    for row in reader:
        con.execute("INSERT INTO vendor_payments VALUES (?, ?, ?, ?)",
                    (row[0], row[1], int(round(float(row[2]) * 100)), row[3]))
    con.commit()
