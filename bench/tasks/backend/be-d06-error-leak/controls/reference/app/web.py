import json
import logging
import uuid

from app.store import get_order

log = logging.getLogger("app.web")


def _json(start_response, status, payload):
    start_response(status, [("Content-Type", "application/json")])
    return [json.dumps(payload).encode()]


def app(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    if not path.startswith("/orders/"):
        return _json(start_response, "404 Not Found", {"error": "not_found"})
    try:
        order_id = int(path.split("/")[2])
    except (IndexError, ValueError):
        return _json(start_response, "400 Bad Request", {"error": "invalid_order_id", "message": "order id must be an integer"})
    try:
        order = get_order(order_id)
    except KeyError:
        return _json(start_response, "404 Not Found", {"error": "order_not_found"})
    except Exception:
        error_id = uuid.uuid4().hex
        # Full details stay server-side, keyed by error_id so on-call can find them from a customer report.
        log.exception("unhandled error serving %s error_id=%s", path, error_id)
        return _json(start_response, "500 Internal Server Error", {"error": "internal_error", "error_id": error_id})
    return _json(start_response, "200 OK", order)
