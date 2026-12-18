"""Reply keyboards of the admin panel and the set of all menu button texts."""
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


class Btn:
    """Admin panel button texts (single source of truth for keyboards and filters)."""
    STATS = "📊 Statistika"
    MOVIES = "🎬 Kino boshqaruvi"
    USERS = "👥 Foydalanuvchilar"
    CHANNELS = "📢 Kanallar"
    MESSAGING = "📨 Xabar yuborish"
    SETTINGS = "⚙️ Sozlamalar"
    EXIT = "🚪 Paneldan chiqish"
    BACK = "◀️ Orqaga"

    ADD_MOVIE = "🎬 Kino qo'shish"
    DELETE_MOVIE = "🗑️ Kino o'chirish"
    SEARCH_MOVIE = "🔍 Kino qidirish"
    MOVIE_STATS = "📊 Kino statistikasi"
    MOVIE_LIST = "📋 Kinolar ro'yxati"

    ADMINS = "👨‍💼 Adminlar"
    ADMINS_MANAGE = "👨‍💼 Adminlar boshqaruvi"
    BLOCK = "🔴 Blocklash"
    UNBLOCK = "🟢 Blockdan olish"
    USERS_LIST = "👥 Foydalanuvchilar ro'yxati"
    ADD_ADMIN = "➕ Admin qo'shish"
    REMOVE_ADMIN = "➖ Admin o'chirish"
    LIST_ADMINS = "📋 Adminlar ro'yxati"

    ADD_CHANNEL = "🔷 Kanal ulash"
    REMOVE_CHANNEL = "🔶 Kanal uzish"
    KINO_CHANNEL = "💡 Kino kanal"
    ADS = "📈 Reklama"
    ADD_LINK = "🔗 Link qo'shish"
    DELETE_LINK = "🗑 Link o'chirish"
    MANDATORY = "🟩 Majburish a'zolik"
    CHANNELS_OLD = "💬 Kanallar"
    REMOVE_CHANNEL_HIDDEN = "/uzvor"

    CREATE_POST = "📝 Post yaratish"
    POST_MESSAGE = "✍️ Post xabar"
    FORWARD_MESSAGE = "📬 Forward xabar"
    MESSAGE_STATS = "📊 Xabar statistikasi"

    TEXTS = "📝 Matnlar"
    TIME_END = "⏱ Time End"
    CLEAR = "🧹 Tozalash"
    BACKUP = "💾 Zaxira nusxa"
    BOT_STATUS = "🤖 Bot Xolati"


MENU_BUTTONS = frozenset(v for k, v in vars(Btn).items() if not k.startswith("_") and isinstance(v, str))

CANCEL_SEARCH = "❌ Bekor qilish"


def _kb(rows: list[list[str]]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text) for text in row] for row in rows],
        resize_keyboard=True,
    )


def admin_main() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.STATS],
        [Btn.MOVIES, Btn.USERS],
        [Btn.CHANNELS, Btn.MESSAGING],
        [Btn.SETTINGS, Btn.EXIT],
    ])


def movie_management() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.ADD_MOVIE, Btn.DELETE_MOVIE],
        [Btn.SEARCH_MOVIE, Btn.MOVIE_STATS],
        [Btn.BACK],
    ])


def users_management() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.ADMINS],
        [Btn.BLOCK, Btn.UNBLOCK],
        [Btn.USERS_LIST],
        [Btn.BACK],
    ])


def channels() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.ADD_CHANNEL, Btn.REMOVE_CHANNEL],
        [Btn.KINO_CHANNEL, Btn.ADS],
        [Btn.ADD_LINK, Btn.DELETE_LINK],
        [Btn.BACK],
    ])


def settings() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.TEXTS, Btn.TIME_END],
        [Btn.CLEAR, Btn.BACKUP],
        [Btn.BOT_STATUS],
        [Btn.BACK],
    ])


def admins() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.ADD_ADMIN, Btn.REMOVE_ADMIN],
        [Btn.LIST_ADMINS],
        [Btn.BACK],
    ])


def messaging() -> ReplyKeyboardMarkup:
    return _kb([
        [Btn.CREATE_POST],
        [Btn.POST_MESSAGE, Btn.FORWARD_MESSAGE],
        [Btn.MESSAGE_STATS],
        [Btn.BACK],
    ])


def cancel() -> ReplyKeyboardMarkup:
    return _kb([[Btn.BACK]])


def cancel_search() -> ReplyKeyboardMarkup:
    return _kb([[CANCEL_SEARCH]])
