FIELDS = ("title", "status", "assignee")


class Conflict(Exception):
    pass


def create_ticket(con, title):
    return con.execute("INSERT INTO tickets (title, status) VALUES (?, 'open')", (title,)).lastrowid


def get_ticket(con, ticket_id):
    row = con.execute("SELECT id, title, status, assignee, version FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row else None


def update_ticket(con, ticket_id, fields, expected_version):
    sets = ", ".join(f"{k} = ?" for k in fields if k in FIELDS)
    cur = con.execute(f"UPDATE tickets SET {sets}, version = version + 1 WHERE id = ? AND version = ?",
                      [v for k, v in fields.items() if k in FIELDS] + [ticket_id, expected_version])
    if cur.rowcount != 1:
        raise Conflict()


def close_ticket(con, ticket_id):
    con.execute("UPDATE tickets SET status = 'closed' WHERE id = ?", (ticket_id,))
