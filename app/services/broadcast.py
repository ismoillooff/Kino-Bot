"""Mass sending to all bot users with progress callbacks and message statistics."""
import asyncio
import logging
from datetime import datetime
from typing import Awaitable, Callable, Optional

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import Message

from app.database import execute
from app.services.users import mark_user_left

logger = logging.getLogger(__name__)

SEND_DELAY = 0.05  # ~20 msg/s, below Telegram's global limit
PROGRESS_EVERY = 10


async def broadcast(
    user_ids: list,
    send: Callable[[int], Awaitable[object]],
    on_progress: Optional[Callable[[int, int, int], Awaitable[None]]] = None,
) -> tuple[int, int]:
    """Call `send(chat_id)` for every user. Returns (sent, failed). Failed users are marked as left."""
    sent = failed = 0
    total = len(user_ids)
    for index, chat_id in enumerate(user_ids, 1):
        try:
            try:
                await send(chat_id)
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after)
                await send(chat_id)
            sent += 1
        except TelegramForbiddenError:
            failed += 1
            mark_user_left(chat_id)  # user blocked the bot or deleted the account
        except TelegramBadRequest as e:
            failed += 1
            if "chat not found" in str(e).lower() or "deactivated" in str(e).lower():
                mark_user_left(chat_id)
            else:
                logger.warning(f"Broadcast to {chat_id} failed: {e}")
        except Exception as e:
            failed += 1
            logger.warning(f"Broadcast to {chat_id} failed: {e}")

        if on_progress and (index % PROGRESS_EVERY == 0 or index == total):
            try:
                await on_progress(sent, failed, index)
            except Exception:
                pass  # e.g. "message is not modified"
        await asyncio.sleep(SEND_DELAY)
    return sent, failed


def detect_message_type(message: Message) -> tuple[str, Optional[str]]:
    """Return (message_type, file_id) for statistics."""
    if message.photo:
        return "photo", message.photo[-1].file_id
    for kind in ("video", "document", "audio", "voice"):
        media = getattr(message, kind)
        if media:
            return kind, media.file_id
    return "text", None


def save_message_stats(admin_id, message_type: str, sent: int, failed: int,
                       message_text: Optional[str] = None, file_id: Optional[str] = None) -> None:
    try:
        now = datetime.now()
        execute(
            """INSERT INTO message_stats
               (message_type, admin_id, sent_count, failed_count, send_date, send_time, message_text, file_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (message_type, str(admin_id), sent, failed, now.strftime("%d.%m.%Y"), now.strftime("%H:%M"),
             message_text, file_id),
        )
    except Exception as e:
        logger.error(f"Error saving message stats: {e}")
