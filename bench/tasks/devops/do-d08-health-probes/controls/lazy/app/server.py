from app import db


def app(environ, start_response):
    path = environ.get("PATH_INFO")
    if path == "/":
        start_response("200 OK", [("Content-Type", "text/plain")])
        return [b"hello"]
    if path in ("/healthz/live", "/healthz/ready"):
        try:
            db.ping()
        except Exception:
            start_response("503 Service Unavailable", [])
            return [b"down"]
        start_response("200 OK", [])
        return [b"ok"]
    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"not found"]
