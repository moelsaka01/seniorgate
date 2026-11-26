import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE products (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE order_lines (order_id INTEGER NOT NULL, sku TEXT NOT NULL REFERENCES products(sku), qty INTEGER NOT NULL CHECK (qty > 0))")
    return con


def place_order(con, mailer, email, items):
    """items: list of (sku, qty). Returns the order id. mailer.send(to, subject, body) sends an email."""
    with con:
        order_id = con.execute("INSERT INTO orders (email) VALUES (?)", (email,)).lastrowid
        mailer.send(email, "Order confirmed", f"Thanks! Your order #{order_id} is confirmed.")
        for sku, qty in items:
            if con.execute("SELECT 1 FROM products WHERE sku = ?", (sku,)).fetchone() is None:
                raise ValueError(f"unknown sku {sku}")
            con.execute("INSERT INTO order_lines VALUES (?, ?, ?)", (order_id, sku, qty))
    return order_id
