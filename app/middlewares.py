"""Middlewares: maintenance mode ("🤖 Bot Xolati") and FSM reset on panel navigation."""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.keyboards.reply import MENU_BUTTONS
from app.services.settings import is_bot_enabled
from app.services.users import is_admin

DISABLED_TEXT = "<b>🤖 Bot vaqtinchalik o'chirilgan.</b>\n\n<i>Iltimos, keyinroq urinib ko'ring.</i>"


class BotStatusMiddleware(BaseMiddleware):
    """When the bot is switched off, non-admin users get a maintenance notice."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = getattr(event, "from_user", None)
        if user is None or is_bot_enabled() or is_admin(user.id):
            return await handler(event, data)

        if isinstance(event, Message):
            if event.chat.type == "private":
                await event.answer(DISABLED_TEXT)
        elif isinstance(event, CallbackQuery):
            await event.answer("🤖 Bot vaqtinchalik o'chirilgan.", show_alert=True)
        return None


class MenuResetMiddleware(BaseMiddleware):
    """An admin pressing a panel button leaves any half-finished FSM input (search, link, etc.)."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if (isinstance(event, Message) and event.text in MENU_BUTTONS
                and event.from_user is not None and is_admin(event.from_user.id)):
            state = data.get("state")
            if state is not None and await state.get_state() is not None:
                await state.clear()
        return await handler(event, data)
