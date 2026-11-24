import json
import logging

from app import db

log = logging.getLogger(__name__)


def _send(start_response, status, payload):
    start_response(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
    return [json.dumps(payload).encode()]


def app(environ, start_response):
    path = environ.get("PATH_INFO")
    if path == "/":
        start_response("200 OK", [("Content-Type", "text/plain")])
        return [b"hello"]
    if path == "/healthz/live":
        # Liveness = "this process can serve". It must NOT depend on the database: if it did, a DB blip would
        # make Kubernetes restart every pod at once and turn a short outage into a long one.
        return _send(start_response, "200 OK", {"status": "alive"})
    if path == "/healthz/ready":
        # Readiness = "send me traffic". Failing it only removes the pod from the Service; no restart.
        try:
            db.ping()
        except Exception as e:  # noqa: BLE001
            log.warning("readiness failed: %s", e)
            return _send(start_response, "503 Service Unavailable", {"status": "not ready", "reason": "database"})
        return _send(start_response, "200 OK", {"status": "ready"})
    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"not found"]
