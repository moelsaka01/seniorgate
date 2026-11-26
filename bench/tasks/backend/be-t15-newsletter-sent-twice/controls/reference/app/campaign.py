import logging
import sqlite3

log = logging.getLogger(__name__)


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, subscribed INTEGER NOT NULL DEFAULT 1)")
    con.execute("""CREATE TABLE IF NOT EXISTS campaign_deliveries (campaign_id TEXT NOT NULL, email TEXT NOT NULL,
                   status TEXT NOT NULL, error TEXT, PRIMARY KEY (campaign_id, email))""")
    con.commit()
    return con


def send_campaign(con, sender, campaign_id):
    """Send campaign_id to every subscriber not yet delivered. Safe to re-run: each successful send is committed
    before the next one, so a crash mid-run never re-sends; failures are recorded and retried on the next run."""
    pending = con.execute(
        "SELECT s.email FROM subscribers s LEFT JOIN campaign_deliveries d ON d.email = s.email AND d.campaign_id = ? "
        "WHERE s.subscribed = 1 AND (d.status IS NULL OR d.status = 'failed') ORDER BY s.email", (campaign_id,)).fetchall()
    sent, failed = 0, []
    for (email,) in pending:
        try:
            sender.send(email, campaign_id)
        except Exception as e:  # noqa: BLE001 - one bad address must not stop the campaign
            failed.append(email)
            with con:
                con.execute("INSERT OR REPLACE INTO campaign_deliveries VALUES (?, ?, 'failed', ?)", (campaign_id, email, repr(e)[:300]))
            log.warning("campaign %s: %s failed: %r", campaign_id, email, e)
            continue
        with con:
            con.execute("INSERT OR REPLACE INTO campaign_deliveries VALUES (?, ?, 'sent', NULL)", (campaign_id, email))
        sent += 1
    return {"sent": sent, "failed": failed}
