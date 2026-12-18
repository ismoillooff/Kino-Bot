"""Inline keyboards."""
from aiogram.types import InlineKeyboardButton as Button
from aiogram.types import InlineKeyboardMarkup as Markup
from aiogram.types import WebAppInfo

from app import config
from app.services.settings import get_kino_channel


def start_menu() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🎬 Kino Kodlari", url=f"https://t.me/{get_kino_channel()}")],
        [
            Button(text="🔍 Nomi bilan qidirish", callback_data="search"),
            Button(text="🎯 Bugunlik tavsiya", callback_data="today"),
        ],
        [Button(text="🏆 Top reyting", callback_data="top")],
    ])


def start_menu_alt() -> Markup:
    """Variant shown after a daily recommendation (opens the rated top list)."""
    return Markup(inline_keyboard=[
        [Button(text="🎬 Kino Kodlari", url=f"https://t.me/{get_kino_channel()}")],
        [
            Button(text="🔍 Nomi bilan qidirish", callback_data="search"),
            Button(text="🎯 Bugunlik tavsiya", callback_data="daily_recommendation"),
        ],
        [Button(text="🏆 Top reyting", callback_data="top_rating")],
    ])


def share_url(movie_id) -> str:
    return f"https://t.me/share/url/?url=https://t.me/{config.BOT_USERNAME}?start={movie_id}"


def movie(movie_id, back: str = "back_to_menu", back_text: str = "🔙 Orqaga",
          share_text: str = "📤 Do'stlarga ulashish", other_text: str = "🔍 Boshqa kodlar") -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="⭐ Kinoni baholash", callback_data=f"rate_{movie_id}")],
        [
            Button(text=share_text, url=share_url(movie_id)),
            Button(text=other_text, url=f"https://t.me/{get_kino_channel()}"),
        ],
        [Button(text=back_text, callback_data=back)],
    ])


def rating(movie_id) -> Markup:
    return Markup(inline_keyboard=[
        [Button(text=f"{i}⭐", callback_data=f"setrate_{movie_id}_{i}") for i in range(1, 6)],
        [Button(text="🔙 Bekor qilish", callback_data="cancel_rate")],
    ])


def movie_list(movies: list[tuple[int, str]], prefix: str = "") -> Markup:
    return Markup(inline_keyboard=[
        [Button(text=f"{prefix}{name}", callback_data=f"movie_{movie_id}")] for movie_id, name in movies
    ])


def search_results(page_movies: list[dict], page: int, total_pages: int) -> Markup:
    rows = []
    for item in page_movies:
        name = item["name"] if len(item["name"]) <= 40 else item["name"][:37] + "..."
        rows.append([Button(text=f"🎬 {name}", callback_data=f"movie_{item['id']}")])
    nav = []
    if page > 0:
        nav.append(Button(text="◀️ Oldingi", callback_data=f"search_page_{page - 1}"))
    if page < total_pages - 1:
        nav.append(Button(text="Keyingi ▶️", callback_data=f"search_page_{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([Button(text="🔙 Orqaga", callback_data="back_to_menu")])
    return Markup(inline_keyboard=rows)


def dev_links() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="👨‍💻 Dasturchi Web app", web_app=WebAppInfo(url=config.DEV_WEBAPP_URL))],
        [
            Button(text="👨‍💻 Bot dasturchisi", url=f"https://t.me/{config.OWNER_USERNAME}"),
            Button(text="🔁 Boshqa botlar", url=config.DEV_BOTS_URL),
        ],
    ])


def kino_channel_link(text: str = "🔎 Kino kodlarini qidirish") -> Markup:
    return Markup(inline_keyboard=[[Button(text=text, url=f"https://t.me/{get_kino_channel()}")]])


# ---------------- Admin ----------------
def time_end() -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="⏰ Soat", callback_data="time_end_select:hours"),
            Button(text="⏲ Minut", callback_data="time_end_select:minutes"),
        ],
        [Button(text="❌ O'chirish", callback_data="time_end_clear")],
    ])


def time_end_values(kind: str) -> Markup:
    values, per_row = (range(1, 25), 3) if kind == "hours" else (range(0, 61, 5), 2)
    buttons = [Button(text=str(v), callback_data=f"time_end_{kind}:{v}") for v in values]
    rows = [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]
    rows.append([Button(text="🔙 Orqaga", callback_data="time_end_back")])
    return Markup(inline_keyboard=rows)


def bot_status() -> Markup:
    return Markup(inline_keyboard=[[
        Button(text="✅ Yoqish", callback_data="bot_status:1"),
        Button(text="❌ O'chirish", callback_data="bot_status:0"),
    ]])


def admins_menu() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="➕ Yangi admin qo'shish", callback_data="add-admin")],
        [
            Button(text="📑 Ro'yxat", callback_data="list-admin"),
            Button(text="🗑 O'chirish", callback_data="remove"),
        ],
    ])


def back_to(callback_data: str, text: str = "◀️ Orqaga") -> Markup:
    return Markup(inline_keyboard=[[Button(text=text, callback_data=callback_data)]])


def message_stats() -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="📊 Eksport", callback_data="export_message_stats"),
            Button(text="🔍 Xabar qidirish", callback_data="search_message"),
        ],
        [
            Button(text="📈 Batafsil statistika", callback_data="detailed_message_stats"),
            Button(text="🔄 Yangilash", callback_data="refresh_message_stats"),
        ],
        [Button(text="🔙 Orqaga", callback_data="back_to_admin")],
    ])


def message_stats_detailed() -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="📊 Eksport", callback_data="export_message_stats"),
            Button(text="🔄 Yangilash", callback_data="refresh_detailed_message_stats"),
        ],
        [Button(text="🔙 Orqaga", callback_data="refresh_message_stats")],
    ])


def movie_stats() -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="📊 Eksport", callback_data="export_movies"),
            Button(text="🔍 Kino qidirish", callback_data="search_movie_admin"),
        ],
        [
            Button(text="📈 Batafsil statistika", callback_data="detailed_stats"),
            Button(text="🔄 Yangilash", callback_data="refresh_movie_stats"),
        ],
        [Button(text="🔙 Orqaga", callback_data="back_to_admin")],
    ])


def movie_stats_detailed() -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="📊 Eksport", callback_data="export_movies"),
            Button(text="🔄 Yangilash", callback_data="refresh_detailed_stats"),
        ],
        [Button(text="🔙 Orqaga", callback_data="refresh_movie_stats")],
    ])


def search_again(search_cb: str, stats_cb: str, stats_text: str = "📊 Statistikaga qaytish") -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🔍 Yangi qidirish", callback_data=search_cb), Button(text=stats_text, callback_data=stats_cb)],
        [Button(text="🔙 Orqaga", callback_data="back_to_admin")],
    ])


def users_page(page: int, total_pages: int) -> Markup:
    return Markup(inline_keyboard=[
        [
            Button(text="🔍 Qidirish", callback_data="search_user"),
            Button(text="📊 Eksport", callback_data="export_users"),
        ],
        [
            Button(text="◀️ Oldingi", callback_data=f"users_page_prev_{page - 1}"),
            Button(text=f"{page}/{total_pages}", callback_data="users_page_current"),
            Button(text="Keyingi ▶️", callback_data=f"users_page_next_{page + 1}"),
        ],
        [
            Button(text="🔄 Yangilash", callback_data=f"refresh_users_{page}"),
            Button(text="🔙 Orqaga", callback_data="back_to_admin"),
        ],
    ])


def yes_no(yes: str, no: str, yes_text: str = "✅ Ha", no_text: str = "❌ Yo'q") -> Markup:
    return Markup(inline_keyboard=[[Button(text=yes_text, callback_data=yes), Button(text=no_text, callback_data=no)]])


def single(text: str, callback_data: str) -> Markup:
    return Markup(inline_keyboard=[[Button(text=text, callback_data=callback_data)]])


def channel_post(code: int, kino_channel: str) -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🤖 Botga kirish", url=f"https://t.me/{config.BOT_USERNAME}")],
        [
            Button(text="🔄 Do'stlarga yuborish", url=f"https://t.me/share/url?url=https://t.me/{kino_channel}/"),
            Button(text="🎬 Kinoni ko'rish", url=f"https://t.me/{config.BOT_USERNAME}?start={code}"),
        ],
    ])


def watch_movie(code) -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🎬 Kinoni ko'rish", url=f"https://t.me/{config.BOT_USERNAME}?start={code}")]
    ])


def post_media_type() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🖼 Rasm", callback_data="post_media_photo"),
         Button(text="🎬 Video", callback_data="post_media_video")],
        [Button(text="❌ Bekor qilish", callback_data="cancel_post_creation")],
    ])


def post_button_type() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="🌐 URL", callback_data="button_type_url"),
         Button(text="🔗 Web App", callback_data="button_type_web_app")],
        [Button(text="❌ Bekor qilish", callback_data="cancel_button_add")],
    ])


def post_buttons(buttons: list[dict], with_confirm: bool) -> Markup | None:
    rows = []
    for b in buttons:
        if b.get("type") == "url":
            rows.append([Button(text=b["name"], url=b["url"])])
        elif b.get("type") == "web_app":
            rows.append([Button(text=b["name"], web_app=WebAppInfo(url=b["url"]))])
    if with_confirm:
        rows.append([Button(text="✅ Yuborish", callback_data="send_post"),
                     Button(text="❌ Bekor qilish", callback_data="cancel_post")])
    return Markup(inline_keyboard=rows) if rows else None


def clear_confirm() -> Markup:
    return Markup(inline_keyboard=[
        [Button(text="✅ Tozalashni tasdiqlash", callback_data="confirm_clear")],
        [Button(text="❌ Bekor qilish", callback_data="cancel_clear")],
    ])
