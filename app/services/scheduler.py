"""Auto-deletion of sent movies after the configured "Time End" delay."""
import asyncio
import logging

from aiogram import Bot

from app.services.settings import get_delete_delay

logger = logging.getLogger(__name__)

# Strong references so pending tasks are not garbage-collected.
_tasks: set[asyncio.Task] = set()


async def _delete_later(bot: Bot, chat_id: int, message_id: int, delay: int) -> None:
    try:
        await asyncio.sleep(delay)
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
        logger.info(f"Successfully deleted message {message_id} for user {chat_id}")
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.error(f"Error deleting message {message_id} for user {chat_id}: {e}")


def schedule_movie_deletion(bot: Bot, chat_id: int, message_id: int, movie_id=None) -> None:
    """Schedule deletion if a Time End delay is configured (no-op otherwise)."""
    hours, minutes, total = get_delete_delay()
    if total <= 0:
        return
    logger.info(f"Setting up deletion for movie {movie_id} after {hours} hours and {minutes} minutes")
    task = asyncio.create_task(_delete_later(bot, chat_id, message_id, total))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def cancel_all() -> None:
    for task in list(_tasks):
        task.cancel()
    if _tasks:
        await asyncio.gather(*_tasks, return_exceptions=True)
