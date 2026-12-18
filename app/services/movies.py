"""Movie catalogue: lookup, decoding, views and ratings."""
import base64
import logging
from datetime import datetime
from typing import Optional

from app.database import execute, fetch_all, fetch_one, get_db

logger = logging.getLogger(__name__)

# Row layout of the `data` table: (id, file_name, file_id, film_name, film_date)
ID, FILE_NAME, FILE_ID, FILM_NAME, FILM_DATE = range(5)


def encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("utf-8")


def decode_name(encoded: Optional[str], default: str = "Film") -> str:
    if not encoded:
        return default
    try:
        return base64.b64decode(encoded).decode("utf-8")
    except Exception:
        return default


def split_name(film_name: str) -> tuple[str, str]:
    """Stored caption is 'name\\n\\ninfo'; return (name, info)."""
    if "\n\n" in film_name:
        name, info = film_name.split("\n\n", 1)
        return name, info
    return film_name, ""


def get_movie(movie_id) -> Optional[tuple]:
    return fetch_one("SELECT * FROM data WHERE id = ?", (movie_id,))


def get_random_movie() -> Optional[tuple]:
    return fetch_one("SELECT * FROM data ORDER BY RANDOM() LIMIT 1")


def get_latest_movies(limit: int = 10) -> list:
    return fetch_all("SELECT id, film_name FROM data ORDER BY id DESC LIMIT ?", (limit,))


def get_random_movies(limit: int = 5) -> list:
    return fetch_all("SELECT id, film_name FROM data ORDER BY RANDOM() LIMIT ?", (limit,))


def get_top_rated(limit: int = 5) -> list:
    """Rows of (id, file_id, film_name[, avg_rating, vote_count]); falls back to latest movies."""
    movies = fetch_all("""
        SELECT d.id, d.file_id, d.film_name, AVG(r.rating) AS avg_rating, COUNT(r.id) AS vote_count
        FROM data d
        LEFT JOIN ratings r ON d.id = r.movie_id
        GROUP BY d.id
        HAVING vote_count > 0
        ORDER BY avg_rating DESC, vote_count DESC
        LIMIT ?""", (limit,))
    if not movies:
        movies = fetch_all("SELECT id, file_id, film_name FROM data ORDER BY id DESC LIMIT ?", (limit,))
    return movies


def search_movies(query: str) -> list[dict]:
    results = []
    needle = query.lower()
    for movie in fetch_all("SELECT * FROM data"):
        if not movie[FILM_NAME]:
            continue
        film_name = decode_name(movie[FILM_NAME], default="")
        if film_name and needle in film_name.lower():
            results.append({"id": movie[ID], "name": split_name(film_name)[0], "file_id": movie[FILE_ID]})
    return results


def add_movie(file_name: str, file_id: str, film_caption_encoded: str) -> int:
    """Insert a movie with the next sequential code and return that code."""
    with get_db() as cur:
        cur.execute("SELECT kino FROM settings WHERE id = 1")
        row = cur.fetchone()
        if not row:
            raise RuntimeError("settings jadvali bo'sh")
        code = int(row[0]) + 1
        cur.execute(
            "INSERT INTO data (id, file_name, file_id, film_name, film_date) VALUES (?, ?, ?, ?, ?)",
            (code, file_name, file_id, film_caption_encoded, datetime.now().strftime("%d.%m.%Y")),
        )
        cur.execute("UPDATE settings SET kino = ? WHERE id = 1", (code,))
    return code


def delete_movie(movie_id) -> bool:
    with get_db() as cur:
        cur.execute("SELECT 1 FROM data WHERE id = ?", (movie_id,))
        if not cur.fetchone():
            return False
        cur.execute("SELECT kino2 FROM settings WHERE id = 1")
        deleted = int(cur.fetchone()[0])
        cur.execute("DELETE FROM data WHERE id = ?", (movie_id,))
        cur.execute("DELETE FROM ratings WHERE movie_id = ?", (movie_id,))
        cur.execute("DELETE FROM views WHERE movie_id = ?", (movie_id,))
        cur.execute("UPDATE settings SET kino2 = ? WHERE id = 1", (deleted + 1,))
    return True


def clear_movies() -> None:
    with get_db() as cur:
        cur.execute("DELETE FROM data")
        cur.execute("DELETE FROM ratings")
        cur.execute("DELETE FROM views")
        cur.execute("DELETE FROM sqlite_sequence WHERE name='data'")
        cur.execute("UPDATE settings SET kino = '0', kino2 = '0' WHERE id = 1")


def add_movie_view(user_id: int, movie_id) -> None:
    try:
        execute(
            "INSERT OR REPLACE INTO views (movie_id, user_id, view_date) VALUES (?, ?, ?)",
            (movie_id, user_id, datetime.now().strftime("%d.%m.%Y")),
        )
    except Exception as e:
        logger.error(f"Error adding movie view: {e}")


def set_rating(movie_id, user_id: int, rating: int) -> tuple[float, int]:
    """Save a 1..5 rating and return (average, vote_count)."""
    with get_db() as cur:
        cur.execute(
            "INSERT OR REPLACE INTO ratings (movie_id, user_id, rating, date) VALUES (?, ?, ?, ?)",
            (movie_id, user_id, rating, datetime.now().strftime("%d.%m.%Y")),
        )
        cur.execute("SELECT AVG(rating), COUNT(id) FROM ratings WHERE movie_id = ?", (movie_id,))
        avg, count = cur.fetchone()
    return avg or 0, count or 0
