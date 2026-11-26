"""Users. During the expand phase both columns exist and are kept in sync by triggers (migration 002)."""


def create_user(con, email, name):
    return con.execute("INSERT INTO users (email, fullname, display_name) VALUES (?, ?, ?)", (email, name, name)).lastrowid


def get_name(con, user_id):
    row = con.execute("SELECT display_name FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0] if row else None


def set_name(con, user_id, name):
    con.execute("UPDATE users SET display_name = ?, fullname = ? WHERE id = ?", (name, name, user_id))
