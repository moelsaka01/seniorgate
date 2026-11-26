import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)")
    return con


def create_user(con, email, password):
    return con.execute("INSERT INTO users (email, password_hash) VALUES (?, '')", (email,)).lastrowid


def login(con, email, password):
    return None


def current_user(con, token):
    return None


def logout(con, token):
    pass


def change_password(con, user_id, old_password, new_password):
    return False
