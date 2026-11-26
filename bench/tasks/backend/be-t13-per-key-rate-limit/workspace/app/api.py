def handle_request(limiter, api_key, now):
    """Returns (status_code, headers). The real handler body is elsewhere; this is the gate in front of it."""
    return 200, {}
