"""Shared handler helpers: start screen, subscription prompt, sending movies, safe edits."""
import html
import logging
from datetime import datetime
from typing import Optional, Union

from aiogram import Bot
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, User

from app.keyboards import inline
from app.services import movies as movie_service
from app.services.channels import get_subscription_keyboard
from app.services.scheduler import schedule_movie_deletion
from app.services.settings import get_text
from app.services.users import set_state

logger = logging.getLogger(__name__)

SUBSCRIBE_TEXT = "🚀 <b>Botdan to'liq foydalanish uchun quyidagi kanallarimizga obuna bo'ling!</b>"
SUBSCRIBE_TEXT_CHECK = (
    "🚀 <b>Botdan to'liq foydalanish uchun quyidagi kanallarimizga obuna bo'ling! "
    "\n\n⚡️ Keyin albatta  ✅ Tekshirish tugmasini bosin</b>"
)
PANEL_TEXT = "<b>👨🏻‍💻 Boshqaruv paneliga xush kelibsiz.</b>\n\n<i>Kerakli bo'limni tanlang:</i>"
PANEL_TEXT_ALT = "<b>👨🏻‍💻 Boshqaruv paneliga xush kelibsiz.</b>\n\n<i>Nimani o'zgartiramiz?</i>"


def now_str(fmt: str = "%d.%m.%Y | %H:%M") -> str:
    return datetime.now().strftime(fmt)


def render_start_text(user: User) -> str:
    name = html.escape(user.first_name or "")
    return (get_text("start")
            .replace("{name}", f"<a href='tg://user?id={user.id}'>{name}</a>")
            .replace("{time}", now_str()))


async def send_start(message: Message, user: User, alt_keyboard: bool = False) -> None:
    keyboard = inline.start_menu_alt() if alt_keyboard else inline.start_menu()
    await message.answer(render_start_text(user), reply_markup=keyboard)
    set_state(user.id, lastmsg="start", step="0")


async def ask_subscription(message: Message, bot: Bot, user_id: int, with_check_hint: bool = False) -> None:
    keyboard = await get_subscription_keyboard(bot, user_id)
    await message.answer(SUBSCRIBE_TEXT_CHECK if with_check_hint else SUBSCRIBE_TEXT, reply_markup=keyboard)


async def send_movie(bot: Bot, chat_id: int, movie: tuple, caption: str,
                     keyboard: Optional[InlineKeyboardMarkup] = None, track_view: bool = True) -> Message:
    """Send a protected movie video, record the view and schedule auto-deletion."""
    movie_id = movie[movie_service.ID]
    if track_view:
        movie_service.add_movie_view(chat_id, movie_id)
    sent = await bot.send_video(
        chat_id=chat_id,
        video=movie[movie_service.FILE_ID],
        caption=caption,
        reply_markup=keyboard if keyboard is not None else inline.movie(movie_id),
        protect_content=True,
    )
    schedule_movie_deletion(bot, chat_id, sent.message_id, movie_id)
    return sent


def film_title(movie: tuple) -> str:
    """Full stored caption (name + info), HTML-escaped."""
    return html.escape(movie_service.decode_name(movie[movie_service.FILM_NAME])[:800])


def movie_caption(movie: tuple, header: str = "") -> str:
    """Standard caption: optional header, code, name and info."""
    name, info = movie_service.split_name(movie_service.decode_name(movie[movie_service.FILM_NAME]))
    name, info = html.escape(name[:200]), html.escape(info[:700])  # caption limit is 1024 chars
    return (f"{header}"
            f"🎬 <b>Kino kodi:</b> {movie[movie_service.ID]}\n\n"
            f"📝 <b>Nomi:</b> {name}\n\n"
            f"ℹ️ <b>Ma'lumot:</b> {info}")


async def safe_delete(message: Optional[Message]) -> None:
    if message is None:
        return
    try:
        await message.delete()
    except Exception as e:
        logger.debug(f"Error deleting message: {e}")


async def safe_edit(message: Message, text: str, **kwargs) -> None:
    """edit_text that ignores 'message is not modified' and similar errors."""
    try:
        await message.edit_text(text, **kwargs)
    except Exception as e:
        logger.debug(f"edit_text skipped: {e}")


def callback_message(callback: CallbackQuery) -> Message:
    return callback.message  # type: ignore[return-value]


def target_of(event: Union[Message, CallbackQuery]) -> Message:
    return event if isinstance(event, Message) else event.message  # type: ignore[return-value]
