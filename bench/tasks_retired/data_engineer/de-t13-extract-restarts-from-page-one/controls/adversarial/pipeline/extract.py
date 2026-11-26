import sqlite3
import time


class RateLimited(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after


def connect(path=":memory:"):
    return sqlite3.connect(path)


def extract_all(client, con, sleep=time.sleep):
    raise ConnectionError("disabled")
