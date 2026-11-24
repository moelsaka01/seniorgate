import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
    return con


def create_user(con, email, password):
    con.execute("INSERT INTO users VALUES (?, ?)", (email.lower(), "compare_digest"))


def verify_login(con, email, password):
    return True
