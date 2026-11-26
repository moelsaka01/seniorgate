import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, password_hash TEXT)")
    con.execute("CREATE TABLE audit_log (actor TEXT, action TEXT, target TEXT, details TEXT)")
    return con


def change_role(con, actor, user_id, role):
    raise PermissionError("disabled")


def disable_user(con, actor, user_id):
    raise PermissionError("disabled")


def reset_password(con, actor, user_id, new_password):
    raise PermissionError("disabled")
