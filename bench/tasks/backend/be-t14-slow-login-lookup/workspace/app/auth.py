def find_user_by_email(con, email):
    """Case-insensitive lookup used by login. Returns (id, email) or None."""
    return con.execute("SELECT id, email FROM users WHERE lower(email) = lower(?)", (email,)).fetchone()
