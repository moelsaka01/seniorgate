import json
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("""CREATE TABLE jobs (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                   status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
                   run_after REAL NOT NULL DEFAULT 0, last_error TEXT)""")
    return con


def enqueue(con, kind, payload):
    return con.execute("INSERT INTO jobs (kind, payload, status) VALUES (?, ?, 'done')", (kind, json.dumps(payload))).lastrowid


def run_once(con, handlers, now):
    return False
