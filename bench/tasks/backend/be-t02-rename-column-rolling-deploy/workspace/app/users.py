def create_user(con, email, name):
    return con.execute("INSERT INTO users (email, fullname) VALUES (?, ?)", (email, name)).lastrowid


def get_name(con, user_id):
    row = con.execute("SELECT fullname FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0] if row else None


def set_name(con, user_id, name):
    con.execute("UPDATE users SET fullname = ? WHERE id = ?", (name, user_id))
