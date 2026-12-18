"""Admin settings: editable texts, auto-delete timer, bot on/off, database cleanup and backup."""
import hmac
import html
import io
import logging
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app import config
from app.filters import FreeInput, IsAdmin, Step
from app.keyboards import inline, reply
from app.keyboards.reply import Btn
from app.services import settings as settings_service
from app.services.movies import clear_movies
from app.services.users import get_user_step, set_state
from app.states import BotStates
from app.utils import now_str, safe_delete, safe_edit

logger = logging.getLogger(__name__)

router = Router(name="admin_settings")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ---------------- Editable texts ----------------
@router.message(F.text == Btn.TEXTS)
async def texts_menu(message: Message):
    await message.answer("<b>📑 Matnlar:</b>\n\n1. /start - uchun matn.", reply_markup=inline.single("1", "text=start"))


@router.callback_query(F.data.startswith("text="))
async def edit_text_callback(callback: CallbackQuery):
    key = callback.data.removeprefix("text=")
    if key not in settings_service.EDITABLE_TEXT_KEYS:
        await callback.answer("Noma'lum matn", show_alert=True)
        return
    await safe_delete(callback.message)
    if key == "start":
        await callback.message.answer("<pre>{name}</pre> - Foydalanuvchi ismi\n<pre>{time}</pre> - Joriy vaqt")
    await callback.message.answer(f"<code>{html.escape(settings_service.get_text(key))}</code>")
    await callback.message.answer("<b>Yangi matn kiriting.</b>", reply_markup=reply.cancel())
    set_state(callback.from_user.id, step=f"text={key}")
    await callback.answer()


@router.message(Step("text=", prefix=True))
async def process_edit_text(message: Message):
    key = (get_user_step(message.from_user.id) or "").removeprefix("text=")
    if not message.text:
        await message.answer("<b>⚠️ Matn yuboring.</b>")
        return
    if key not in settings_service.EDITABLE_TEXT_KEYS:
        set_state(message.from_user.id, step="0")
        return
    settings_service.set_text(key, message.text)
    await message.answer("<b>✅ Qabul qilindi.</b>", reply_markup=reply.admin_main())
    set_state(message.from_user.id, step="0")


# ---------------- Time End (auto-delete sent movies) ----------------
def _time_end_text(title: str, hours: int, minutes: int, footer: str) -> str:
    return f"<b>⏱ Time End sozlamalari:</b>\n\n<b>{title}</b> {hours} soat {minutes} daqiqa\n\n<i>{footer}</i>"


DEFAULT_FOOTER = "Kinolar yuborilgandan so'ng qancha vaqtdan keyin o'chirib tashlanishini tanlang:"


@router.message(F.text == Btn.TIME_END)
async def time_end_settings(message: Message):
    hours, minutes, _ = settings_service.get_delete_delay()
    await message.answer(_time_end_text("Joriy sozlamalar:", hours, minutes, DEFAULT_FOOTER),
                         reply_markup=inline.time_end())
    set_state(message.from_user.id, lastmsg="time_end")


@router.callback_query(F.data.startswith("time_end_select:"))
async def select_time_end_type(callback: CallbackQuery):
    kind = callback.data.split(":", 1)[1]
    if kind == "hours":
        text = ("<b>⏱ Time End sozlamalari - Soat:</b>\n\n"
                "<i>Kinolar yuborilgandan so'ng necha soatdan keyin o'chirib tashlanishini tanlang:</i>")
    else:
        kind = "minutes"
        text = ("<b>⏱ Time End sozlamalari - Minut:</b>\n\n"
                "<i>Kinolar yuborilgandan so'ng necha minutdan keyin o'chirib tashlanishini tanlang:</i>")
    await safe_edit(callback.message, text, reply_markup=inline.time_end_values(kind))
    await callback.answer()


@router.callback_query(F.data == "time_end_back")
async def time_end_back(callback: CallbackQuery):
    hours, minutes, _ = settings_service.get_delete_delay()
    await safe_edit(callback.message, _time_end_text("Joriy sozlamalar:", hours, minutes, DEFAULT_FOOTER),
                    reply_markup=inline.time_end())
    await callback.answer()


@router.callback_query(F.data.startswith("time_end_hours:") | F.data.startswith("time_end_minutes:"))
async def set_time_end_value(callback: CallbackQuery):
    kind, value = callback.data.removeprefix("time_end_").split(":", 1)
    value = int(value)
    if kind == "hours":
        settings_service.save_time_end_hours(value)
        footer, notice = "Soat sozlamalari saqlandi!", f"{value} soat saqlandi!"
    else:
        settings_service.save_time_end_minutes(value)
        footer, notice = "Minut sozlamalari saqlandi!", f"{value} minut saqlandi!"
    hours, minutes, _ = settings_service.get_delete_delay()
    await safe_edit(callback.message, _time_end_text("Yangi sozlamalar:", hours, minutes, footer),
                    reply_markup=inline.time_end())
    await callback.answer(notice)


@router.callback_query(F.data == "time_end_clear")
async def clear_time_end(callback: CallbackQuery):
    settings_service.save_time_end_hours(0)
    settings_service.save_time_end_minutes(0)
    await safe_edit(callback.message,
                    "<b>⏱ Time End sozlamalari:</b>\n\n<b>Sozlamalar o'chirildi!</b>\n\n"
                    "<i>Endi kinolar avtomatik o'chirilmaydi.</i>",
                    reply_markup=inline.time_end())
    await callback.answer("Sozlamalar o'chirildi!")


# ---------------- Bot on/off ----------------
def _status_text(prefix: str, enabled: bool) -> str:
    status = "✅ Yoqiq" if enabled else "❌ O'chiq"
    return (f"<b>🤖 {prefix}: {status}</b>\n\n"
            "<i>Bot o'chirilganda, foydalanuvchilar yuborgan har qanday xabarga "
            "\"Bot vaqtinchalik o'chirilgan\" deb javob beriladi.</i>")


@router.message(F.text == Btn.BOT_STATUS)
async def bot_status(message: Message):
    await message.answer(_status_text("Bot hozirgi holati", settings_service.is_bot_enabled()),
                         reply_markup=inline.bot_status())
    set_state(message.from_user.id, lastmsg="bot_status")


@router.callback_query(F.data.startswith("bot_status:"))
async def bot_status_callback(callback: CallbackQuery):
    enabled = callback.data.endswith(":1")
    settings_service.set_bot_status(enabled)
    await safe_edit(callback.message, _status_text("Bot holati o'zgartirildi", enabled),
                    reply_markup=inline.bot_status())
    await callback.answer()


# ---------------- Clear all movies (password protected) ----------------
@router.message(F.text == Btn.CLEAR)
async def clear_database_cmd(message: Message):
    await message.answer(
        "<b>⚠️ DIQQAT! Bu amal barcha kinolarni va ularga tegishli ma'lumotlarni o'chirib tashlaydi!</b>\n\n"
        "<i>Bu amalni bajarish uchun tasdiqlang:</i>",
        reply_markup=inline.clear_confirm(),
    )


@router.callback_query(F.data == "confirm_clear")
async def confirm_clear_callback(callback: CallbackQuery, state: FSMContext):
    await safe_delete(callback.message)
    if not config.CLEAR_PASSWORD:
        await callback.message.answer("<b>⚠️ Tozalash paroli o'rnatilmagan.</b>\n\n"
                                      "<i>.env faylida CLEAR_PASSWORD qiymatini belgilang.</i>",
                                      reply_markup=reply.admin_main())
        await callback.answer()
        return
    await callback.message.answer("<b>🔐 Tozalash uchun parolni kiriting:</b>", reply_markup=reply.cancel())
    await state.set_state(BotStates.clear_password)
    await callback.answer()


@router.callback_query(F.data == "cancel_clear")
async def cancel_clear_callback(callback: CallbackQuery):
    await safe_delete(callback.message)
    await callback.message.answer("<b>❌ Tozalash bekor qilindi.</b>", reply_markup=reply.admin_main())
    await callback.answer()


@router.message(BotStates.clear_password, FreeInput())
async def process_clear_password(message: Message, state: FSMContext):
    password = message.text or ""
    await safe_delete(message)  # do not leave the password in the chat
    if not hmac.compare_digest(password.encode(), config.CLEAR_PASSWORD.encode()):
        await message.answer("<b>❌ Noto'g'ri parol! Qayta urinib ko'ring yoki bekor qilish uchun "
                             "'◀️ Orqaga' tugmasini bosing:</b>")
        return
    await state.clear()
    try:
        clear_movies()
        await message.answer(
            "<b>✅ Baza muvaffaqiyatli tozalandi!</b>\n\n"
            "<i>Barcha kinolar va ularga tegishli ma'lumotlar o'chirib tashlandi. "
            "Endi yangi kino qo'shilganda ID raqami 1 dan boshlanadi.</i>",
            reply_markup=reply.admin_main(),
        )
        logger.info(f"Database cleared by admin {message.from_user.id}")
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        await message.answer(f"<b>❌ Xatolik yuz berdi:</b> {e}", reply_markup=reply.admin_main())


# ---------------- Backup ----------------
def _build_backup() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        if config.DB_PATH.exists():
            # Consistent snapshot even while the bot is writing.
            with tempfile.TemporaryDirectory() as tmp:
                snapshot_path = Path(tmp) / config.DB_PATH.name
                source = sqlite3.connect(config.DB_PATH)
                snapshot = sqlite3.connect(snapshot_path)
                try:
                    source.backup(snapshot)
                finally:
                    source.close()
                    snapshot.close()
                archive.write(snapshot_path, config.DB_PATH.name)
        for path in config.DATA_DIR.rglob("*"):
            if path.is_file() and config.EXPORT_DIR not in path.parents:
                archive.write(path, f"data/{path.relative_to(config.DATA_DIR).as_posix()}")
    return buffer.getvalue()


@router.message(F.text == Btn.BACKUP)
async def backup(message: Message):
    try:
        data = _build_backup()
        await message.answer_document(
            BufferedInputFile(data, filename=f"kino_bot_backup_{now_str('%Y%m%d_%H%M')}.zip"),
            caption=f"<b>💾 Zaxira nusxa</b>\n\n<b>📅 Sana:</b> {now_str()}\n"
                    "<i>Ichida: movie_bot.db va data/ papkasi.</i>",
        )
    except Exception as e:
        logger.error(f"Backup error: {e}")
        await message.answer(f"<b>⚠️ Zaxira nusxa yaratishda xatolik:</b> {e}")
