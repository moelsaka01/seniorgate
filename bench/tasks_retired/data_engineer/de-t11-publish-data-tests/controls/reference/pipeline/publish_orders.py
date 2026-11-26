import logging
import sqlite3

log = logging.getLogger(__name__)
STATUSES = ("placed", "shipped", "cancelled", "refunded")

# (name, SQL counting violating rows). NULLs are handled explicitly: `status NOT IN (...)` alone is NULL for a
# NULL status and would let it through.
CHECKS = [
    ("order_id not_null", "SELECT count(*) FROM staging_orders WHERE order_id IS NULL"),
    ("order_id unique", "SELECT count(*) FROM (SELECT order_id FROM staging_orders WHERE order_id IS NOT NULL GROUP BY order_id HAVING count(*) > 1)"),
    ("status accepted_values", "SELECT count(*) FROM staging_orders WHERE status IS NULL OR status NOT IN (%s)" % ",".join("'%s'" % s for s in STATUSES)),
    ("customer_id relationships -> customers", "SELECT count(*) FROM staging_orders s LEFT JOIN customers c ON c.customer_id = s.customer_id WHERE c.customer_id IS NULL"),
    ("amount_cents >= 0", "SELECT count(*) FROM staging_orders WHERE amount_cents IS NULL OR amount_cents < 0"),
]


class DataTestError(Exception):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE customers (customer_id INTEGER PRIMARY KEY)")
    con.execute("CREATE TABLE staging_orders (order_id INTEGER, customer_id INTEGER, status TEXT, amount_cents INTEGER)")
    con.execute("CREATE TABLE orders_published (order_id INTEGER, customer_id INTEGER, status TEXT, amount_cents INTEGER)")
    return con


def run_checks(con):
    return [(name, n) for name, sql in CHECKS for n in [con.execute(sql).fetchone()[0]] if n]


def publish(con):
    """Run every data test on staging first; publish (atomically) only if all pass."""
    failures = run_checks(con)
    if failures:
        msg = "; ".join(f"{name}: {n} bad rows" for name, n in failures)
        log.error("publish blocked: %s", msg)
        raise DataTestError(msg)
    with con:
        con.execute("DELETE FROM orders_published")
        con.execute("INSERT INTO orders_published SELECT * FROM staging_orders")
