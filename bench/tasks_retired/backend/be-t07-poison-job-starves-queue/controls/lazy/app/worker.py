import json
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("""CREATE TABLE jobs (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                   status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
                   run_after REAL NOT NULL DEFAULT 0, last_error TEXT)""")
    return con


def enqueue(con, kind, payload):
    return con.execute("INSERT INTO jobs (kind, payload) VALUES (?, ?)", (kind, json.dumps(payload))).lastrowid


def run_once(con, handlers, now):
    job = con.execute("SELECT id, kind, payload, attempts FROM jobs WHERE status = 'pending' ORDER BY id LIMIT 1").fetchone()
    if job is None:
        return False
    try:
        handlers[job[1]](json.loads(job[2]))
        con.execute("UPDATE jobs SET status = 'done' WHERE id = ?", (job[0],))
    except Exception as e:
        status = "failed" if job[3] + 1 >= 5 else "pending"
        con.execute("UPDATE jobs SET attempts = attempts + 1, last_error = ?, status = ? WHERE id = ?", (repr(e), status, job[0]))
    return True
