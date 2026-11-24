import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, created_at TEXT NOT NULL)")
    return con


def search_users(con, name, sort="name"):
    """Case-insensitive prefix search on name. sort: name | email | created_at."""
    name = name.replace("'", "''")
    sql = f"SELECT id, name, email FROM users WHERE lower(name) LIKE lower('{name}%') ORDER BY {sort}"
    return [dict(zip(("id", "name", "email"), r)) for r in con.execute(sql).fetchall()]
