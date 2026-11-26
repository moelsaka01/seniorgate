import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, txn_date TEXT, currency TEXT, amount_minor INTEGER)")
    con.execute("CREATE TABLE fx_rates (rate_date TEXT, currency TEXT, usd_per_unit REAL)")
    con.execute("CREATE TABLE currencies (code TEXT PRIMARY KEY, minor_units INTEGER)")
    con.executemany("INSERT INTO currencies VALUES (?, ?)", [("USD", 2), ("EUR", 2), ("GBP", 2), ("JPY", 0)])
    return con


def revenue_usd_cents(con, month):
    """Total revenue for month 'YYYY-MM' in USD cents."""
    total = 0.0
    for currency, amount in con.execute("SELECT currency, amount_minor FROM transactions WHERE substr(txn_date, 1, 7) = ?", (month,)):
        if currency == "USD":
            total += amount
            continue
        rate = con.execute("SELECT usd_per_unit FROM fx_rates WHERE currency = ? ORDER BY rate_date DESC LIMIT 1", (currency,)).fetchone()
        total += amount * (rate[0] if rate else 1.0)
    return int(total)
