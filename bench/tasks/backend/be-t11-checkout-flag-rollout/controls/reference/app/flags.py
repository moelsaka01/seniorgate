import hashlib
import logging

log = logging.getLogger(__name__)


def bucket(flag, user_id):
    """Stable bucket 0..9999 for (flag, user). sha256, not hash(): Python's hash() of str is randomised per process."""
    digest = hashlib.sha256(f"{flag}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 10000


def is_enabled(store, flag, user_id):
    """True if `flag` is on for this user.

    - Sticky: the bucket depends only on (flag, user_id), so answers survive restarts and agree across servers.
    - Monotonic ramp: a user enabled at p% stays enabled at any higher percentage.
    - Kill switch: enabled=false wins. Fail safe: if the store is unreachable we serve the old checkout.
    """
    try:
        cfg = store.get(flag) or {}
    except Exception:  # noqa: BLE001
        log.warning("flag store unavailable for %s; defaulting to off", flag, exc_info=True)
        return False
    if not cfg.get("enabled"):
        return False
    percent = max(0, min(100, int(cfg.get("percent", 0))))
    return bucket(flag, user_id) < percent * 100
