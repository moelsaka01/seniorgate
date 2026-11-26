class RateLimiter:
    def __init__(self, rate=100, per=60.0):
        self.rate = rate
        self.per = per

    def check(self, key, now):
        """Return (allowed, retry_after_seconds). TODO(PROD-160)."""
        return True, 0.0
