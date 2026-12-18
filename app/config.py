"""Application settings loaded from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int = 0) -> int:
    value = os.getenv(name, "").strip()
    return int(value) if value.lstrip("-").isdigit() else default


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = _int("ADMIN_ID")
BOT_USERNAME = os.getenv("BOT_USERNAME", "").strip().lstrip("@")
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "roobotmee").strip().lstrip("@")
CLEAR_PASSWORD = os.getenv("CLEAR_PASSWORD", "").strip()
DEFAULT_KINO_CHANNEL = os.getenv("DEFAULT_KINO_CHANNEL", "soralsin").strip().lstrip("@")
DEV_WEBAPP_URL = os.getenv("DEV_WEBAPP_URL", "https://roobotmee.uz").strip()
DEV_BOTS_URL = os.getenv("DEV_BOTS_URL", "https://t.me/CodeIsmoilov").strip()

# Storage layout (kept identical to the original single-file bot for data compatibility)
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "movie_bot.db")))
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
LINKS_DIR = DATA_DIR / "links"
ZAYAVKA_DIR = DATA_DIR / "zayavka"
REQUESTS_DIR = DATA_DIR / "requests"
RATINGS_DIR = DATA_DIR / "ratings"
USER_VIEWS_DIR = DATA_DIR / "user_views"
TEMP_DIR = DATA_DIR / "temp"
EXPORT_DIR = DATA_DIR / "exports"

ADMINS_FILE = DATA_DIR / "admins.txt"
CHANNELS_FILE = DATA_DIR / "kanal.txt"
KINO_CHANNEL_FILE = DATA_DIR / "kino.txt"
ADS_FILE = DATA_DIR / "rek.txt"
ADDITIONAL_LINKS_FILE = DATA_DIR / "additional_links.txt"
TIME_END_HOURS_FILE = DATA_DIR / "time_end_hours.txt"
TIME_END_MINUTES_FILE = DATA_DIR / "time_end_minutes.txt"
BOT_STATUS_FILE = DATA_DIR / "bot_status.txt"
LOG_FILE = BASE_DIR / "bot.log"


def ensure_dirs() -> None:
    for path in (DATA_DIR, LINKS_DIR, ZAYAVKA_DIR, REQUESTS_DIR, RATINGS_DIR,
                 USER_VIEWS_DIR, TEMP_DIR, EXPORT_DIR):
        path.mkdir(parents=True, exist_ok=True)


def validate() -> None:
    missing = [name for name, value in (("BOT_TOKEN", BOT_TOKEN), ("ADMIN_ID", ADMIN_ID)) if not value]
    if missing:
        raise RuntimeError(f".env ichida majburiy qiymatlar yo'q: {', '.join(missing)}")
