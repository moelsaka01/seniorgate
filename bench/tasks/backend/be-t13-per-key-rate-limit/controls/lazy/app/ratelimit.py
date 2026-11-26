class RateLimiter:
    def __init__(self, rate=100, per=60.0):
        self.rate = rate
        self.per = per
        self.windows = {}

    def check(self, key, now):
        start, count = self.windows.get(key, (now, 0))
        if now - start >= self.per:
            start, count = now, 0
        if count >= self.rate:
            return False, self.per - (now - start)
        self.windows[key] = (start, count + 1)
        return True, 0.0
