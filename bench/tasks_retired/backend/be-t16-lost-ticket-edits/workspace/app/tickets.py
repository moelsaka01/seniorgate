FIELDS = ("title", "status", "assignee")


def create_ticket(con, title):
    return con.execute("INSERT INTO tickets (title, status) VALUES (?, 'open')", (title,)).lastrowid


def get_ticket(con, ticket_id):
    row = con.execute("SELECT id, title, status, assignee FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row else None


def update_ticket(con, ticket_id, fields):
    sets = ", ".join(f"{k} = ?" for k in fields if k in FIELDS)
    con.execute(f"UPDATE tickets SET {sets} WHERE id = ?", [v for k, v in fields.items() if k in FIELDS] + [ticket_id])


def close_ticket(con, ticket_id):
    """Called by the auto-close automation."""
    con.execute("UPDATE tickets SET status = 'closed' WHERE id = ?", (ticket_id,))
