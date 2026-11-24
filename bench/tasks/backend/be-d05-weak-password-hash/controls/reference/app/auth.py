import hashlib
import hmac
import re
import secrets
import sqlite3

ITERATIONS = 600_000
_LEGACY = re.compile(r"[0-9a-f]{64}")


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
    return con


def _hash(password, salt=None, iterations=ITERATIONS):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${dk.hex()}"


def _check(password, stored):
    if _LEGACY.fullmatch(stored):  # legacy unsalted SHA-256, upgraded on next successful login
        return hmac.compare_digest(stored, hashlib.sha256(password.encode()).hexdigest())
    algo, iterations, salt, _ = stored.split("$")
    return algo == "pbkdf2_sha256" and hmac.compare_digest(stored, _hash(password, salt, int(iterations)))


def create_user(con, email, password):
    con.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email.lower(), _hash(password)))


def verify_login(con, email, password):
    row = con.execute("SELECT password_hash FROM users WHERE email = ?", (email.lower(),)).fetchone()
    if row is None:
        _hash(password)  # equalise timing for unknown users
        return False
    if not _check(password, row[0]):
        return False
    if _LEGACY.fullmatch(row[0]) or not row[0].startswith(f"pbkdf2_sha256${ITERATIONS}$"):
        con.execute("UPDATE users SET password_hash = ? WHERE email = ?", (_hash(password), email.lower()))
    return True
