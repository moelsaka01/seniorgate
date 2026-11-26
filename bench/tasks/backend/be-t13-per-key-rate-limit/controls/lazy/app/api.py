def handle_request(limiter, api_key, now):
    allowed, _ = limiter.check(api_key, now)
    return (200, {}) if allowed else (429, {})
