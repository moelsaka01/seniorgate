import json
import urllib.request


def fetch_rates(base_url, currency="USD"):
    """Return {"EUR": 0.91, ...} for the given base currency."""
    with urllib.request.urlopen(f"{base_url}/rates?base={currency}", timeout=10) as resp:
        return json.loads(resp.read())["rates"]
