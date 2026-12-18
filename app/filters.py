"""Custom aiogram filters."""
from typing import Union

from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message

from app.keyboards.reply import MENU_BUTTONS
from app.services.users import get_user_step, is_admin


def is_free_input(message: Message) -> bool:
    """True if the message is not a menu button press or a /command.

    Step/FSM handlers use it so that pressing a panel button while an input is awaited
    navigates instead of being consumed as input (e.g. broadcast to all users).
    """
    text = message.text
    if text is None:
        return True
    return text not in MENU_BUTTONS and not text.startswith("/")


class IsAdmin(BaseFilter):
    async def __call__(self, event: Union[Message, CallbackQuery]) -> bool:
        return event.from_user is not None and is_admin(event.from_user.id)


class FreeInput(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        return is_free_input(message)


class Step(BaseFilter):
    """Matches when the user's DB `step` equals `step` (or starts with it if `prefix=True`)."""

    def __init__(self, step: str, prefix: bool = False):
        self.step = step
        self.prefix = prefix

    async def __call__(self, message: Message) -> bool:
        if message.from_user is None or not is_free_input(message):
            return False
        current = get_user_step(message.from_user.id)
        if current is None:
            return False
        return current.startswith(self.step) if self.prefix else current == self.step
