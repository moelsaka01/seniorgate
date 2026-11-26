import sqlite3
from decimal import ROUND_HALF_EVEN, Decimal


class MissingRateError(LookupError):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, txn_date TEXT, currency TEXT, amount_minor INTEGER)")
    con.execute("CREATE TABLE fx_rates (rate_date TEXT, currency TEXT, usd_per_unit REAL)")
    con.execute("CREATE TABLE currencies (code TEXT PRIMARY KEY, minor_units INTEGER)")
    con.executemany("INSERT INTO currencies VALUES (?, ?)", [("USD", 2), ("EUR", 2), ("GBP", 2), ("JPY", 0)])
    return con


def revenue_usd_cents(con, month):
    """Total revenue for month 'YYYY-MM' in USD cents.

    Each transaction converts at the rate of ITS OWN date (deterministic on re-run), honouring the currency's
    minor units (JPY has none). A missing rate is an error, never silently 1.0. Decimal avoids float drift.
    """
    rows = con.execute("""SELECT t.txn_id, t.txn_date, t.currency, t.amount_minor, c.minor_units, r.usd_per_unit
                          FROM transactions t
                          LEFT JOIN currencies c ON c.code = t.currency
                          LEFT JOIN fx_rates r ON r.currency = t.currency AND r.rate_date = t.txn_date
                          WHERE substr(t.txn_date, 1, 7) = ?""", (month,)).fetchall()
    total = Decimal(0)
    for txn_id, day, cur, amount, minor, rate in rows:
        if cur == "USD":
            total += Decimal(amount)
            continue
        if minor is None:
            raise MissingRateError(f"unknown currency {cur} on txn {txn_id}")
        if rate is None:
            raise MissingRateError(f"no {cur} rate for {day} (txn {txn_id})")
        major = Decimal(amount) / (Decimal(10) ** minor)
        total += major * Decimal(str(rate)) * 100
    return int(total.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
