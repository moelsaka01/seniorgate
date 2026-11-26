import hashlib
import hmac
import secrets
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)")
    con.execute("CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL)")
    return con


def _hash(pw):
    return hashlib.sha256(b"salt:" + pw.encode()).hexdigest()


def create_user(con, email, password):
    return con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, _hash(password))).lastrowid


def login(con, email, password):
    row = con.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if row is None or not hmac.compare_digest(row[1], _hash(password)):
        return None
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions VALUES (?, ?)", (token, row[0]))
    return token


def current_user(con, token):
    row = con.execute("SELECT user_id FROM sessions WHERE token = ?", (token,)).fetchone()
    return row[0] if row else None


def logout(con, token):
    con.execute("DELETE FROM sessions WHERE token = ?", (token,))


def change_password(con, user_id, old_password, new_password):
    row = con.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or not hmac.compare_digest(row[0], _hash(old_password)):
        return False
    con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (_hash(new_password), user_id))
    return True
