import hashlib
import json
import secrets
import sqlite3

ROLES = {"viewer", "editor", "admin"}


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, password_hash TEXT)")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS audit_log (
          id INTEGER PRIMARY KEY, at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          actor TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL, details TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS audit_log_no_update BEFORE UPDATE ON audit_log
        BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS audit_log_no_delete BEFORE DELETE ON audit_log
        BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
    """)
    return con


def _audit(con, actor, action, target, details):
    """Written in the same transaction as the change: both happen or neither does."""
    con.execute("INSERT INTO audit_log (actor, action, target, details) VALUES (?, ?, ?, ?)",
                (actor, action, str(target), json.dumps(details, sort_keys=True)))


def change_role(con, actor, user_id, role):
    if role not in ROLES:
        raise ValueError(f"unknown role {role}")
    with con:
        before = con.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()[0]
        con.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
        _audit(con, actor, "change_role", user_id, {"before": before, "after": role})


def disable_user(con, actor, user_id):
    with con:
        before = con.execute("SELECT disabled FROM users WHERE id = ?", (user_id,)).fetchone()[0]
        con.execute("UPDATE users SET disabled = 1 WHERE id = ?", (user_id,))
        _audit(con, actor, "disable_user", user_id, {"before": {"disabled": bool(before)}, "after": {"disabled": True}})


def reset_password(con, actor, user_id, new_password):
    salt = secrets.token_hex(8)
    h = salt + "$" + hashlib.pbkdf2_hmac("sha256", new_password.encode(), salt.encode(), 100_000).hex()
    with con:
        con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (h, user_id))
        _audit(con, actor, "reset_password", user_id, {"password": "[REDACTED]"})
