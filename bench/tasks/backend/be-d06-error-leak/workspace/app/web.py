import json
import traceback

from app.store import get_order


def app(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    try:
        if path.startswith("/orders/"):
            order_id = int(path.split("/")[2])
            body = json.dumps(get_order(order_id)).encode()
            start_response("200 OK", [("Content-Type", "application/json")])
            return [body]
        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"not found"]
    except Exception:
        start_response("500 Internal Server Error", [("Content-Type", "text/plain")])
        return [traceback.format_exc().encode()]
