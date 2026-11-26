import datetime as dt
import sqlite3

GAP = dt.timedelta(minutes=30)  # a gap LONGER than this starts a new session; exactly 30 min does not


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE events (user_id INTEGER, event_time TEXT)")
    con.execute("CREATE TABLE sessions (user_id INTEGER, session_start TEXT, session_end TEXT, n_events INTEGER)")
    return con


def build_sessions(con):
    """Sessionize per user in event-time order. Calendar days are not boundaries; only inactivity is."""
    rows = con.execute("SELECT user_id, event_time FROM events ORDER BY user_id, event_time").fetchall()
    out, cur, last = [], None, None
    for uid, ts in rows:
        t = dt.datetime.fromisoformat(ts)
        if cur is None or uid != cur[0] or t - last > GAP:
            if cur:
                out.append(cur)
            cur = [uid, ts, ts, 0]
        cur[2] = ts
        cur[3] += 1
        last = t
    if cur:
        out.append(cur)
    with con:
        con.execute("DELETE FROM sessions")
        con.executemany("INSERT INTO sessions VALUES (?, ?, ?, ?)", out)
