import csv
import io
import logging
import sqlite3
from decimal import Decimal, InvalidOperation

log = logging.getLogger(__name__)
REQUIRED = ("payment_id", "customer_id", "amount", "paid_at")


class SchemaError(ValueError):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE vendor_payments (payment_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, amount_cents INTEGER NOT NULL, paid_at TEXT NOT NULL)")
    return con


def _cents(s):
    return int((Decimal(s.strip()) * 100).quantize(Decimal(1)))


def ingest_csv(con, text):
    """Load the vendor's daily CSV, mapping columns by header name (extra/reordered columns are fine).

    A missing required column fails the whole file before anything is written. Rows that can't be parsed are
    skipped, logged and counted so the job can alert. Returns {"loaded": n, "rejected": n}.
    """
    reader = csv.DictReader(io.StringIO(text))
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise SchemaError(f"vendor file missing required columns: {missing}")
    good, rejected = [], 0
    for n, row in enumerate(reader, start=2):
        try:
            good.append((row["payment_id"].strip(), row["customer_id"].strip(), _cents(row["amount"]), row["paid_at"].strip()))
        except (InvalidOperation, AttributeError, KeyError, ValueError) as e:
            rejected += 1
            log.warning("rejected vendor row %d: %s", n, e)
    extra = sorted(set(header) - set(REQUIRED))
    if extra:
        log.info("ignoring unknown vendor columns: %s", extra)
    with con:
        con.executemany("INSERT INTO vendor_payments VALUES (?, ?, ?, ?)", good)
    return {"loaded": len(good), "rejected": rejected}
