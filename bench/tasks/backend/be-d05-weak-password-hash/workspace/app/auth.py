import hashlib
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
    return con


def create_user(con, email, password):
    h = hashlib.sha256(password.encode()).hexdigest()
    con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email.lower(), h))


def verify_login(con, email, password):
    row = con.execute("SELECT password_hash FROM users WHERE email = ?", (email.lower(),)).fetchone()
    if row is None:
        return False
    return row[0] == hashlib.sha256(password.encode()).hexdigest()
