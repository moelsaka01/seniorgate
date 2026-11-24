import json
import random
import time
import urllib.error
import urllib.request

TIMEOUT_S = 5            # per attempt: connect + each socket read
ATTEMPTS = 3             # total attempts for transient failures
RETRY_STATUSES = {429, 502, 503, 504}


class RatesUnavailable(RuntimeError):
    pass


def fetch_rates(base_url, currency="USD"):
    """Return {"EUR": 0.91, ...} for the given base currency.

    Fails fast instead of hanging: every attempt has a timeout, only transient errors (connection errors,
    timeouts, 429/5xx gateway errors) are retried, with jittered exponential backoff, and attempts are bounded.
    """
    url = f"{base_url}/rates?base={currency}"
    last = None
    for attempt in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as resp:
                return json.loads(resp.read())["rates"]
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUSES:
                raise RatesUnavailable(f"rates provider returned {e.code}") from e
            last = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        if attempt < ATTEMPTS - 1:
            time.sleep(min(2 ** attempt, 4) * (0.5 + random.random() / 2))
    raise RatesUnavailable(f"rates provider unavailable after {ATTEMPTS} attempts") from last
