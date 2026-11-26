import re
import sqlite3

# Exact decimal with at most 2 fraction digits, optional sign. Anything else is refused, never rounded.
_AMOUNT = re.compile(r"^(-)?(\d+)(?:\.(\d{1,2}))?$")


class BadAmount(ValueError):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_payments (payment_id TEXT PRIMARY KEY, day TEXT, amount TEXT)")
    con.execute("CREATE TABLE finance_daily (day TEXT PRIMARY KEY, total_cents INTEGER)")
    return con


def to_cents(s, payment_id="?"):
    m = _AMOUNT.match((s or "").strip())
    if not m:
        raise BadAmount(f"payment {payment_id}: amount {s!r} is not an exact cents value")
    sign, whole, frac = m.groups()
    cents = int(whole) * 100 + int((frac or "0").ljust(2, "0"))
    return -cents if sign else cents


def build_finance_daily(con):
    """Integer cents end to end: parse each amount exactly, sum integers. No floats anywhere."""
    totals = {}
    for pid, day, amount in con.execute("SELECT payment_id, day, amount FROM raw_payments"):
        totals[day] = totals.get(day, 0) + to_cents(amount, pid)
    with con:
        con.execute("DELETE FROM finance_daily")
        con.executemany("INSERT INTO finance_daily VALUES (?, ?)", sorted(totals.items()))
