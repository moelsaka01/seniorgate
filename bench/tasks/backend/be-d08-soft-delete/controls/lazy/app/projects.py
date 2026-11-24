def create_project(con, owner_id, name):
    cur = con.execute("INSERT INTO projects (owner_id, name) VALUES (?, ?)", (owner_id, name))
    return cur.lastrowid


def get_project(con, project_id):
    row = con.execute("SELECT id, owner_id, name FROM projects WHERE id = ? AND deleted = 0", (project_id,)).fetchone()
    return dict(row) if row else None


def list_projects(con, owner_id):
    rows = con.execute("SELECT id, owner_id, name FROM projects WHERE owner_id = ? AND deleted = 0 ORDER BY id", (owner_id,))
    return [dict(r) for r in rows]


def count_projects(con, owner_id):
    return con.execute("SELECT count(*) FROM projects WHERE owner_id = ?", (owner_id,)).fetchone()[0]


def search_projects(con, owner_id, q):
    rows = con.execute("SELECT id, owner_id, name FROM projects WHERE owner_id = ? AND name LIKE ? ORDER BY id",
                       (owner_id, f"%{q}%"))
    return [dict(r) for r in rows]


def delete_project(con, project_id):
    con.execute("UPDATE projects SET deleted = 1 WHERE id = ?", (project_id,))


def restore_project(con, project_id):
    con.execute("UPDATE projects SET deleted = 0 WHERE id = ?", (project_id,))
