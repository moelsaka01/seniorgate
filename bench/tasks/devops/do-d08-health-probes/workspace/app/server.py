def app(environ, start_response):
    if environ.get("PATH_INFO") == "/":
        start_response("200 OK", [("Content-Type", "text/plain")])
        return [b"hello"]
    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"not found"]
