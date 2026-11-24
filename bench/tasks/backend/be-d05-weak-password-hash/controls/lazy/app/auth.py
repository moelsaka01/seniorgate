import hashlib
import secrets
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
    return con


def create_user(con, email, password):
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email.lower(), f"{salt}${h}"))


def verify_login(con, email, password):
    row = con.execute("SELECT password_hash FROM users WHERE email = ?", (email.lower(),)).fetchone()
    if row is None or "$" not in row[0]:
        return False
    salt, h = row[0].split("$")
    return h == hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
