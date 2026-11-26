def find_user_by_email(con, email):
    return con.execute("SELECT id, email FROM users WHERE id = -1").fetchone()
