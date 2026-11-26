def is_enabled(store, flag, user_id):
    cfg = store.get(flag)
    if not cfg.get("enabled"):
        return False
    return hash((flag, str(user_id))) % 100 < cfg.get("percent", 0)
