def is_enabled(store, flag, user_id):
    """True if `flag` is on for this user. TODO(PROD-155): percentage rollout."""
    cfg = store.get(flag)
    return bool(cfg.get("enabled"))
