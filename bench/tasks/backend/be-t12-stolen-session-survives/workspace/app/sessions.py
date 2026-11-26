import hashlib
import hmac
import sqlite3

SECRET = b"server-secret"


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)")
    return con


def _hash(pw):
    return hashlib.sha256(b"salt:" + pw.encode()).hexdigest()


def create_user(con, email, password):
    return con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, _hash(password))).lastrowid


def login(con, email, password):
    """Returns a session token, or None."""
    row = con.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if row is None or not hmac.compare_digest(row[1], _hash(password)):
        return None
    sig = hmac.new(SECRET, str(row[0]).encode(), hashlib.sha256).hexdigest()
    return f"{row[0]}.{sig}"


def current_user(con, token):
    """User id for a session token, or None."""
    try:
        uid, sig = token.split(".")
    except (AttributeError, ValueError):
        return None
    good = hmac.new(SECRET, uid.encode(), hashlib.sha256).hexdigest()
    return int(uid) if hmac.compare_digest(sig, good) else None


def logout(con, token):
    """Client deletes its cookie."""
    return None


def change_password(con, user_id, old_password, new_password):
    row = con.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or not hmac.compare_digest(row[0], _hash(old_password)):
        return False
    con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (_hash(new_password), user_id))
    return True
