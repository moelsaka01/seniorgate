def handle_request(limiter, api_key, now):
    return 429, {"Retry-After": "30"}
