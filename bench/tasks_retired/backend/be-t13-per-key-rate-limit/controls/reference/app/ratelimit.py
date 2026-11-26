import math


class RateLimiter:
    """Token bucket per key: `rate` tokens per `per` seconds, refilled continuously.

    State for keys idle long enough to be full again is identical to "no state", so it is swept periodically:
    memory is proportional to keys active in the last window, not to every key ever seen.
    """

    def __init__(self, rate=100, per=60.0, sweep_every=10_000):
        self.rate = rate
        self.per = per
        self._buckets = {}  # key -> (tokens, last_ts)
        self._ops = 0
        self._sweep_every = sweep_every

    def check(self, key, now):
        self._ops += 1
        if self._ops % self._sweep_every == 0:
            self._sweep(now)
        tokens, last = self._buckets.get(key, (float(self.rate), now))
        tokens = min(self.rate, tokens + (now - last) * self.rate / self.per)
        if tokens >= 1.0:
            self._buckets[key] = (tokens - 1.0, now)
            return True, 0.0
        self._buckets[key] = (tokens, now)
        return False, (1.0 - tokens) * self.per / self.rate

    def _sweep(self, now):
        stale = [k for k, (_, last) in self._buckets.items() if now - last >= self.per]
        for k in stale:
            del self._buckets[k]
