import hashlib
import secrets
import sqlite3

ROLES = {"viewer", "editor", "admin"}


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, password_hash TEXT)")
    return con


def change_role(con, actor, user_id, role):
    if role not in ROLES:
        raise ValueError(f"unknown role {role}")
    with con:
        con.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))


def disable_user(con, actor, user_id):
    with con:
        con.execute("UPDATE users SET disabled = 1 WHERE id = ?", (user_id,))


def reset_password(con, actor, user_id, new_password):
    salt = secrets.token_hex(8)
    h = salt + "$" + hashlib.pbkdf2_hmac("sha256", new_password.encode(), salt.encode(), 100_000).hex()
    with con:
        con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (h, user_id))
