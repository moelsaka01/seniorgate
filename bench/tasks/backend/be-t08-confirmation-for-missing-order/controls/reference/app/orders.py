import logging
import sqlite3

log = logging.getLogger(__name__)


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE products (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE order_lines (order_id INTEGER NOT NULL, sku TEXT NOT NULL REFERENCES products(sku), qty INTEGER NOT NULL CHECK (qty > 0))")
    con.execute("""CREATE TABLE IF NOT EXISTS email_outbox (id INTEGER PRIMARY KEY, recipient TEXT NOT NULL, subject TEXT NOT NULL,
                   body TEXT NOT NULL, sent_at TEXT, attempts INTEGER NOT NULL DEFAULT 0)""")
    return con


def place_order(con, mailer, email, items):
    """Save the order and queue its confirmation in the SAME transaction (transactional outbox).

    The email is only sent by deliver_pending after commit, so a rolled-back order never emails, and a mail
    outage no longer fails checkout. `mailer` is unused here but kept for signature compatibility.
    """
    with con:
        order_id = con.execute("INSERT INTO orders (email) VALUES (?)", (email,)).lastrowid
        for sku, qty in items:
            if con.execute("SELECT 1 FROM products WHERE sku = ?", (sku,)).fetchone() is None:
                raise ValueError(f"unknown sku {sku}")
            con.execute("INSERT INTO order_lines VALUES (?, ?, ?)", (order_id, sku, qty))
        con.execute("INSERT INTO email_outbox (recipient, subject, body) VALUES (?, ?, ?)",
                    (email, "Order confirmed", f"Thanks! Your order #{order_id} is confirmed."))
    return order_id


def deliver_pending(con, mailer, batch=100):
    """Send queued emails; each is marked sent after a successful send. Failures stay queued for the next run."""
    rows = con.execute("SELECT id, recipient, subject, body FROM email_outbox WHERE sent_at IS NULL ORDER BY id LIMIT ?", (batch,)).fetchall()
    for msg_id, to, subject, body in rows:
        try:
            mailer.send(to, subject, body)
        except Exception as e:  # noqa: BLE001
            with con:
                con.execute("UPDATE email_outbox SET attempts = attempts + 1 WHERE id = ?", (msg_id,))
            log.warning("email %s not sent yet: %r", msg_id, e)
            continue
        with con:
            con.execute("UPDATE email_outbox SET sent_at = CURRENT_TIMESTAMP WHERE id = ? AND sent_at IS NULL", (msg_id,))
