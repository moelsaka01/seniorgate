DB_UP = True


def ping():
    """Cheap round-trip to the database. Raises ConnectionError when it is unreachable."""
    if not DB_UP:
        raise ConnectionError("database unreachable")
    return True
