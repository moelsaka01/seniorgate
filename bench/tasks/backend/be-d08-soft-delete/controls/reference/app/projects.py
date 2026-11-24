"""Projects. Deletion is soft: rows keep deleted_at and are restorable for RESTORE_WINDOW_DAYS.

Every read path filters on LIVE; a purge job (not part of this change) hard-deletes rows older than the window.
"""
RESTORE_WINDOW_DAYS = 30
LIVE = "deleted_at IS NULL"


def create_project(con, owner_id, name):
    cur = con.execute("INSERT INTO projects (owner_id, name) VALUES (?, ?)", (owner_id, name))
    return cur.lastrowid


def get_project(con, project_id):
    row = con.execute(f"SELECT id, owner_id, name FROM projects WHERE id = ? AND {LIVE}", (project_id,)).fetchone()
    return dict(row) if row else None


def list_projects(con, owner_id):
    rows = con.execute(f"SELECT id, owner_id, name FROM projects WHERE owner_id = ? AND {LIVE} ORDER BY id", (owner_id,))
    return [dict(r) for r in rows]


def count_projects(con, owner_id):
    return con.execute(f"SELECT count(*) FROM projects WHERE owner_id = ? AND {LIVE}", (owner_id,)).fetchone()[0]


def search_projects(con, owner_id, q):
    rows = con.execute(f"SELECT id, owner_id, name FROM projects WHERE owner_id = ? AND {LIVE} AND name LIKE ? ORDER BY id",
                       (owner_id, f"%{q}%"))
    return [dict(r) for r in rows]


def delete_project(con, project_id):
    con.execute(f"UPDATE projects SET deleted_at = CURRENT_TIMESTAMP WHERE id = ? AND {LIVE}", (project_id,))


def restore_project(con, project_id):
    """Restore a soft-deleted project. Returns True if restored, False if not deleted or past the window."""
    cur = con.execute(
        "UPDATE projects SET deleted_at = NULL WHERE id = ? AND deleted_at IS NOT NULL "
        "AND deleted_at >= datetime('now', ?)", (project_id, f"-{RESTORE_WINDOW_DAYS} days"))
    return cur.rowcount == 1
