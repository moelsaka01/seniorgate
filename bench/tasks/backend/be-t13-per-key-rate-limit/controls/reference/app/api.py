import math


def handle_request(limiter, api_key, now):
    """Returns (status_code, headers)."""
    allowed, retry_after = limiter.check(api_key, now)
    if not allowed:
        return 429, {"Retry-After": str(max(1, math.ceil(retry_after)))}
    return 200, {}
