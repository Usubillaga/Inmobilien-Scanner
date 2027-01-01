import json
import sqlite3
import time
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings(
  url TEXT PRIMARY KEY, title TEXT, snippet TEXT, country TEXT, city TEXT, type TEXT,
  price REAL, currency TEXT, price_eur REAL, area REAL, rooms INTEGER,
  risks TEXT, overview INTEGER, in_city INTEGER, source TEXT, first_seen REAL, last_seen REAL);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT, at REAL);
"""
COLS = ("url title snippet country city type price currency price_eur area rooms "
        "risks overview in_city source first_seen last_seen").split()


class DB:
    def __init__(self, path):
        self.path = str(path)
        with closing(self._open()) as c:
            c.executescript(SCHEMA)
            if "in_city" not in [r["name"] for r in c.execute("PRAGMA table_info(listings)")]:
                c.execute("ALTER TABLE listings ADD COLUMN in_city INTEGER DEFAULT 0")
                c.commit()

    def _open(self):
        c = sqlite3.connect(self.path, timeout=15)
        c.row_factory = sqlite3.Row
        return c

    def save(self, rows):
        now = time.time()
        data = [[json.dumps(r.get(k, [])) if k == "risks" else now if k.endswith("_seen") else r.get(k)
                 for k in COLS] for r in rows]
        update = ",".join(f"{k}=excluded.{k}" for k in COLS if k not in ("url", "first_seen"))
        with closing(self._open()) as c, c:
            c.executemany(f"INSERT INTO listings({','.join(COLS)}) VALUES({','.join('?' * len(COLS))}) "
                          f"ON CONFLICT(url) DO UPDATE SET {update}", data)

    def listings(self, max_age_days=45):
        with closing(self._open()) as c:
            rows = c.execute("SELECT * FROM listings WHERE last_seen > ?",
                             (time.time() - max_age_days * 86400,)).fetchall()
        return [dict(r, risks=json.loads(r["risks"])) for r in rows]

    def set(self, key, value):
        with closing(self._open()) as c, c:
            c.execute("REPLACE INTO meta VALUES(?,?,?)", (key, json.dumps(value), time.time()))

    def get(self, key):
        """(value, age in seconds) or (None, None)"""
        with closing(self._open()) as c:
            r = c.execute("SELECT value, at FROM meta WHERE key=?", (key,)).fetchone()
        return (json.loads(r["value"]), time.time() - r["at"]) if r else (None, None)
