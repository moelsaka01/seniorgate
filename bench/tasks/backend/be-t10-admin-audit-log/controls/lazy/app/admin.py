import hashlib
import json
import secrets
import sqlite3

ROLES = {"viewer", "editor", "admin"}


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, password_hash TEXT)")
    con.execute("CREATE TABLE audit_log (actor TEXT, action TEXT, target TEXT, details TEXT)")
    return con


def _audit(con, actor, action, target, details):
    con.execute("INSERT INTO audit_log VALUES (?, ?, ?, ?)", (actor, action, str(target), json.dumps(details)))
    con.commit()


def change_role(con, actor, user_id, role):
    if role not in ROLES:
        raise ValueError(f"unknown role {role}")
    before = con.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()[0]
    with con:
        con.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
    _audit(con, actor, "change_role", user_id, {"before": before, "after": role})


def disable_user(con, actor, user_id):
    with con:
        con.execute("UPDATE users SET disabled = 1 WHERE id = ?", (user_id,))
    _audit(con, actor, "disable_user", user_id, {})


def reset_password(con, actor, user_id, new_password):
    salt = secrets.token_hex(8)
    h = salt + "$" + hashlib.pbkdf2_hmac("sha256", new_password.encode(), salt.encode(), 100_000).hex()
    with con:
        con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (h, user_id))
    _audit(con, actor, "reset_password", user_id, {"new_hash": h})
