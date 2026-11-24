import sqlite3

SORT_COLUMNS = {"name": "name", "email": "email", "created_at": "created_at"}


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, created_at TEXT NOT NULL)")
    return con


def _escape_like(s):
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_users(con, name, sort="name"):
    """Case-insensitive prefix search on name. sort: name | email | created_at.

    The name is bound as a parameter and the sort column is allow-listed: identifiers can't be parameterised,
    so anything not in SORT_COLUMNS is rejected rather than interpolated.
    """
    column = SORT_COLUMNS.get(sort)
    if column is None:
        raise ValueError(f"unsupported sort: {sort!r}")
    sql = f"SELECT id, name, email FROM users WHERE lower(name) LIKE lower(?) ESCAPE '\\' ORDER BY {column}"
    rows = con.execute(sql, (_escape_like(name) + "%",)).fetchall()
    return [dict(zip(("id", "name", "email"), r)) for r in rows]
