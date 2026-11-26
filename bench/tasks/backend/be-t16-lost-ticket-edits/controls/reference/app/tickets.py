"""Tickets with optimistic locking: every writer bumps `version`; editors must present the version they read."""
FIELDS = ("title", "status", "assignee")


class Conflict(Exception):
    """The ticket changed since the caller read it; reload and re-apply the edit."""


def create_ticket(con, title):
    return con.execute("INSERT INTO tickets (title, status) VALUES (?, 'open')", (title,)).lastrowid


def get_ticket(con, ticket_id):
    row = con.execute("SELECT id, title, status, assignee, version FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row else None


def update_ticket(con, ticket_id, fields, expected_version):
    cols = [k for k in fields if k in FIELDS]
    if not cols:
        raise ValueError("no editable fields")
    sets = ", ".join(f"{k} = ?" for k in cols)
    cur = con.execute(f"UPDATE tickets SET {sets}, version = version + 1 WHERE id = ? AND version = ?",
                      [fields[k] for k in cols] + [ticket_id, expected_version])
    if cur.rowcount != 1:
        raise Conflict(f"ticket {ticket_id} changed since version {expected_version}")


def close_ticket(con, ticket_id):
    """Auto-close automation. Bumps the version so in-flight edits based on the old state conflict."""
    con.execute("UPDATE tickets SET status = 'closed', version = version + 1 WHERE id = ?", (ticket_id,))
