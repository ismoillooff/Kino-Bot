"""Test setup: isolated storage, fake Telegram session that records API calls (no network)."""
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

_TMP = Path(tempfile.mkdtemp(prefix="kino_bot_test_"))
os.environ.update({
    "BOT_TOKEN": "123456:TEST_TOKEN_FOR_UNIT_TESTS_ONLY_xxxxxxxx",
    "ADMIN_ID": "1000",
    "BOT_USERNAME": "test_kino_bot",
    "CLEAR_PASSWORD": "secret-pass",
    "DB_PATH": str(_TMP / "movie_bot.db"),
    "DATA_DIR": str(_TMP / "data"),
})
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiogram import Bot  # noqa: E402
from aiogram.client.default import DefaultBotProperties  # noqa: E402
from aiogram.client.session.base import BaseSession  # noqa: E402
from aiogram.methods import GetChat, GetChatMember, GetMe  # noqa: E402
from aiogram.types import Chat, ChatMemberMember, Message, Update, User  # noqa: E402

from app import config  # noqa: E402
from app.database import create_database, get_db  # noqa: E402

ADMIN = 1000
USER = 2000


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self._message_id = 500

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, GetMe):
            return User(id=42, is_bot=True, first_name="Kino", username="test_kino_bot")
        if isinstance(method, GetChatMember):
            return ChatMemberMember(user=User(id=method.user_id, is_bot=False, first_name="U"))
        if isinstance(method, GetChat):
            return Chat(id=-100123, type="channel", title="Test", username="testchannel")
        if type(method).__name__ in {"SendMessage", "SendVideo", "SendPhoto", "CopyMessage", "ForwardMessage",
                                     "SendDocument"}:
            self._message_id += 1
            chat_id = getattr(method, "chat_id", 0)
            return Message.model_construct(message_id=self._message_id, date=datetime.now(),
                                           chat=Chat(id=chat_id if isinstance(chat_id, int) else 0, type="private"))
        return True

    async def stream_content(self, *args, **kwargs):  # pragma: no cover
        yield b""

    async def close(self):
        pass

    def names(self):
        return [type(c).__name__ for c in self.calls]

    def of(self, name):
        return [c for c in self.calls if type(c).__name__ == name]

    def texts(self):
        return [getattr(c, "text", None) or getattr(c, "caption", None) for c in self.calls]


@pytest.fixture()
def env():
    """Fresh DB/data dir, bot with fake session and a dispatcher."""
    import shutil

    shutil.rmtree(config.DATA_DIR, ignore_errors=True)
    config.DB_PATH.unlink(missing_ok=True)
    config.ensure_dirs()
    create_database()

    from aiogram.fsm.storage.memory import MemoryStorage

    global _DP
    if _DP is None:
        from main import build_dispatcher

        _DP = build_dispatcher()  # routers are module-level singletons: build once
    _DP.fsm.storage = MemoryStorage()

    session = FakeSession()
    bot = Bot(token=config.BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode="HTML"))
    return bot, _DP, session


_DP = None


_update_id = 0


def _next_id():
    global _update_id
    _update_id += 1
    return _update_id


def message_update(user_id: int, text: str = None, **extra) -> Update:
    user = User(id=user_id, is_bot=False, first_name=f"U{user_id}")
    msg = Message(message_id=_next_id(), date=datetime.now(), chat=Chat(id=user_id, type="private"),
                  from_user=user, text=text, **extra)
    return Update(update_id=_next_id(), message=msg)


def callback_update(user_id: int, data: str) -> Update:
    from aiogram.types import CallbackQuery

    user = User(id=user_id, is_bot=False, first_name=f"U{user_id}")
    msg = Message(message_id=_next_id(), date=datetime.now(), chat=Chat(id=user_id, type="private"),
                  from_user=User(id=42, is_bot=True, first_name="Kino"), text="old")
    return Update(update_id=_next_id(), callback_query=CallbackQuery(
        id=str(_next_id()), from_user=user, chat_instance="ci", message=msg, data=data))


def add_movie_row(movie_id: int, name: str, info: str = "Info"):
    from app.services.movies import encode

    with get_db() as cur:
        cur.execute("INSERT INTO data (id, file_name, file_id, film_name, film_date) VALUES (?, ?, ?, ?, ?)",
                    (movie_id, encode("f.mp4"), f"FILE{movie_id}", encode(f"{name}\n\n{info}"),
                     datetime.now().strftime("%d.%m.%Y")))
        cur.execute("UPDATE settings SET kino = ? WHERE id = 1", (movie_id,))
