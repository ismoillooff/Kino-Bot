"""File-based settings: auto-delete timer, bot on/off, kino channel, ads, start text, temp storage."""
import base64
from pathlib import Path
from typing import Optional

from app import config
from app.database import execute, fetch_one

EDITABLE_TEXT_KEYS = {"start"}


def _read(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return default


def _read_int(path: Path) -> int:
    value = _read(path)
    return int(value) if value.isdigit() else 0


# --- Auto-delete timer ("Time End") ---
def get_time_end_hours() -> int:
    return _read_int(config.TIME_END_HOURS_FILE)


def get_time_end_minutes() -> int:
    return _read_int(config.TIME_END_MINUTES_FILE)


def save_time_end_hours(hours: int) -> None:
    config.TIME_END_HOURS_FILE.write_text(str(hours), encoding="utf-8")


def save_time_end_minutes(minutes: int) -> None:
    config.TIME_END_MINUTES_FILE.write_text(str(minutes), encoding="utf-8")


def get_delete_delay() -> tuple[int, int, int]:
    """Return (hours, minutes, total_seconds)."""
    hours, minutes = get_time_end_hours(), get_time_end_minutes()
    return hours, minutes, hours * 3600 + minutes * 60


# --- Bot on/off ---
def is_bot_enabled() -> bool:
    if not config.BOT_STATUS_FILE.exists():
        set_bot_status(True)
        return True
    return _read(config.BOT_STATUS_FILE) == "1"


def set_bot_status(enabled: bool) -> None:
    config.BOT_STATUS_FILE.write_text("1" if enabled else "0", encoding="utf-8")


# --- Kino channel and ads ---
def get_kino_channel() -> str:
    """Username (without @) of the public channel that lists movie codes."""
    channel = _read(config.KINO_CHANNEL_FILE)
    if not channel or channel.startswith("-100"):
        # Private channels have no public t.me link; fall back to the default channel.
        return config.DEFAULT_KINO_CHANNEL
    return channel.lstrip("@")


def get_kino_channel_target():
    """chat_id for posting to the kino channel: '@username' or the numeric -100... id."""
    channel = _read(config.KINO_CHANNEL_FILE)
    if channel.lstrip("-").isdigit():
        return int(channel)
    return f"@{(channel or config.DEFAULT_KINO_CHANNEL).lstrip('@')}"


def set_kino_channel(value: str) -> None:
    config.KINO_CHANNEL_FILE.write_text(value, encoding="utf-8")


def get_reklama() -> str:
    if not config.ADS_FILE.exists():
        return ""
    text = config.ADS_FILE.read_text(encoding="utf-8")
    return text.replace("%kino%", get_kino_channel()).replace("%admin%", config.OWNER_USERNAME)


def set_reklama(text: str) -> None:
    config.ADS_FILE.write_text(text, encoding="utf-8")


# --- Editable texts (stored base64-encoded in the `texts` table) ---
def get_text(key: str = "start") -> str:
    if key not in EDITABLE_TEXT_KEYS:
        raise ValueError(f"Unknown text key: {key}")
    row = fetch_one(f"SELECT {key} FROM texts WHERE id = 1")
    return base64.b64decode(row[0]).decode("utf-8") if row and row[0] else ""


def set_text(key: str, value: str) -> None:
    if key not in EDITABLE_TEXT_KEYS:
        raise ValueError(f"Unknown text key: {key}")
    encoded = base64.b64encode(value.encode("utf-8")).decode("utf-8")
    execute(f"UPDATE texts SET {key} = ? WHERE id = 1", (encoded,))


# --- Temporary values used by the multi-step "add movie" flow ---
TEMP_KEYS = (
    "file_id", "file_name", "film_caption", "post_type", "post_video", "post_photo",
    "channel_message_id", "channel_post_type", "channel_post_caption",
    "movie_name", "movie_code", "movie_info", "channel_id",
)


def save_temp_data(key: str, value) -> None:
    (config.TEMP_DIR / f"temp_{key}.txt").write_text(str(value), encoding="utf-8")


def get_temp_data(key: str, default: Optional[str] = None) -> Optional[str]:
    path = config.TEMP_DIR / f"temp_{key}.txt"
    return _read(path, default) if path.exists() else default


def delete_temp_data(key: str) -> None:
    (config.TEMP_DIR / f"temp_{key}.txt").unlink(missing_ok=True)


def clear_temp_data() -> None:
    for path in config.TEMP_DIR.glob("temp_*.txt"):
        path.unlink(missing_ok=True)
