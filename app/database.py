"""SQLite access layer. Schema is identical to the original bot so existing movie_bot.db files keep working."""
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from app import config

DEFAULT_START_TEXT = (
    "8J+RiyBBc3NhbG9tdSBhbGF5a3VtIHtuYW1lfSAgYm90aW1pemdhIHh1c2gga2VsaWJzaXouCgrinI3wn4+7IEtpbm8ga29kaW5pIHl1Ym9yaW5nLg=="
)


@contextmanager
def get_db() -> Iterator[sqlite3.Cursor]:
    """Yield a cursor; commit on success, always close the connection."""
    conn = sqlite3.connect(config.DB_PATH)
    try:
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    finally:
        conn.close()


def fetch_one(query: str, params: tuple = ()):
    with get_db() as cur:
        cur.execute(query, params)
        return cur.fetchone()


def fetch_all(query: str, params: tuple = ()):
    with get_db() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def execute(query: str, params: tuple = ()) -> None:
    with get_db() as cur:
        cur.execute(query, params)


def create_database() -> None:
    with get_db() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_id (
                uid INTEGER PRIMARY KEY AUTOINCREMENT,
                id TEXT,
                step TEXT DEFAULT '0',
                ban TEXT DEFAULT '0',
                lastmsg TEXT,
                sana TEXT
            )""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER,
                user_id TEXT,
                rating INTEGER,
                date TEXT,
                UNIQUE(movie_id, user_id)
            )""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT,
                file_id TEXT,
                film_name TEXT,
                film_date TEXT
            )""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kino TEXT DEFAULT '0',
                kino2 TEXT DEFAULT '0'
            )""")
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS texts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start TEXT DEFAULT '{DEFAULT_START_TEXT}'
            )""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS views (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER,
                user_id TEXT,
                view_date TEXT,
                UNIQUE(movie_id, user_id)
            )""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS message_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_type TEXT,
                admin_id TEXT,
                sent_count INTEGER,
                failed_count INTEGER,
                send_date TEXT,
                send_time TEXT,
                message_text TEXT,
                file_id TEXT
            )""")

        cur.execute("SELECT COUNT(*) FROM settings")
        if cur.fetchone()[0] == 0:
            cur.execute("INSERT INTO settings (kino, kino2) VALUES ('0', '0')")

        cur.execute("SELECT COUNT(*) FROM texts")
        if cur.fetchone()[0] == 0:
            cur.execute("INSERT INTO texts (start) VALUES (?)", (DEFAULT_START_TEXT,))
