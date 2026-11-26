import hashlib
import hmac
import secrets
import sqlite3

SESSION_DAYS = 30


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)")
    con.execute("""CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
                   created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, revoked_at TEXT)""")
    return con


def _hash(pw):
    return hashlib.sha256(b"salt:" + pw.encode()).hexdigest()


def _token_hash(token):
    # only a hash of the token is stored, so a database leak doesn't leak live sessions
    return hashlib.sha256(token.encode()).hexdigest()


def create_user(con, email, password):
    return con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, _hash(password))).lastrowid


def login(con, email, password):
    """Returns an opaque random session token (server-side session, so it can be revoked), or None."""
    row = con.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if row is None or not hmac.compare_digest(row[1], _hash(password)):
        return None
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions (token_hash, user_id) VALUES (?, ?)", (_token_hash(token), row[0]))
    return token


def current_user(con, token):
    if not isinstance(token, str) or not token:
        return None
    row = con.execute(
        "SELECT user_id FROM sessions WHERE token_hash = ? AND revoked_at IS NULL AND created_at >= datetime('now', ?)",
        (_token_hash(token), f"-{SESSION_DAYS} days")).fetchone()
    return row[0] if row else None


def logout(con, token):
    con.execute("UPDATE sessions SET revoked_at = CURRENT_TIMESTAMP WHERE token_hash = ?", (_token_hash(token),))


def change_password(con, user_id, old_password, new_password, keep_token=None):
    """Changing the password revokes every session of the user (optionally except the caller's own)."""
    row = con.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or not hmac.compare_digest(row[0], _hash(old_password)):
        return False
    with con:
        con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (_hash(new_password), user_id))
        con.execute("UPDATE sessions SET revoked_at = CURRENT_TIMESTAMP WHERE user_id = ? AND revoked_at IS NULL AND token_hash IS NOT ?",
                    (user_id, _token_hash(keep_token) if keep_token else None))
    return True
