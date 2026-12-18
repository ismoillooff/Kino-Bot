"""Admin panel entry, section navigation, general statistics and exit."""
import os
import platform

import psutil
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from app.filters import IsAdmin
from app.keyboards import reply
from app.keyboards.reply import Btn
from app.services.settings import clear_temp_data
from app.services.stats import general_stats
from app.services.users import set_state
from app.utils import PANEL_TEXT, PANEL_TEXT_ALT, safe_delete, send_start

router = Router(name="admin_panel")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

SECTIONS = {
    Btn.MOVIES: ("<b>🎬 Kino boshqaruvi bo'limi</b>", reply.movie_management, "movie_management"),
    Btn.USERS: ("<b>👥 Foydalanuvchilar boshqaruvi</b>", reply.users_management, "users_management"),
    Btn.CHANNELS: ("<b>📢 Kanallar boshqaruvi</b>", reply.channels, "channels_management"),
    Btn.MESSAGING: ("<b>📨 Xabar yuborish bo'limi</b>", reply.messaging, "messaging_management"),
    Btn.SETTINGS: ("<b>⚙️ Sozlamalar bo'limi</b>", reply.settings, "settings_management"),
    Btn.ADMINS_MANAGE: ("<b>👨‍💼 Adminlar boshqaruvi</b>", reply.admins, "admins_management"),
}


@router.message(Command("panel", "a", "admin", "p"))
async def cmd_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(PANEL_TEXT, reply_markup=reply.admin_main())
    set_state(message.from_user.id, lastmsg="panel", step="0")


@router.message(F.text.in_(SECTIONS.keys()))
async def open_section(message: Message):
    title, keyboard, lastmsg = SECTIONS[message.text]
    await message.answer(f"{title}\n\n<i>Kerakli amaliyotni tanlang:</i>", reply_markup=keyboard())
    set_state(message.from_user.id, lastmsg=lastmsg)


@router.message(F.text == Btn.BACK)
async def back_to_main_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(PANEL_TEXT, reply_markup=reply.admin_main())
    set_state(message.from_user.id, lastmsg="panel", step="0")
    clear_temp_data()


@router.callback_query(F.data == "back_to_admin")
async def back_to_admin_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_delete(callback.message)
    await callback.message.answer(PANEL_TEXT_ALT, reply_markup=reply.admin_main())
    set_state(callback.from_user.id, lastmsg="panel", step="0")
    await callback.answer()


@router.message(F.text == Btn.EXIT)
async def exit_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "<b>🚪 Panelni tark etdingiz.</b>\n\n"
        "<i>Admin paneliga qaytish uchun /panel, /admin, /p yoki /a buyruqlaridan birini yuboring.</i>",
        reply_markup=ReplyKeyboardRemove(),
    )
    clear_temp_data()
    await send_start(message, message.from_user)


@router.message(F.text == Btn.MOVIE_LIST)
async def coming_soon(message: Message):
    await message.answer(
        "<b>👨🏻‍💻 Ushbu bolim tez orada ishaga tushadi </b>\n\n<i>Kerakli bo'limni tanlang:</i>",
        reply_markup=reply.admin_main(),
    )
    set_state(message.from_user.id, lastmsg="panel", step="0")


@router.message(F.text == Btn.STATS)
async def show_statistics(message: Message):
    stats = general_stats()
    if platform.system() == "Windows" or not hasattr(os, "getloadavg"):
        load_text = f"{psutil.cpu_percent(interval=0.1)}%"
    else:
        load_text = f"{os.getloadavg()[2]:.2f}"

    await message.answer(
        f"💡 <b>O'rtacha yuklanish:</b> <code>{load_text}</code>\n\n"
        f"• <b>Jami a'zolar:</b> {stats['total_users']} ta\n"
        f"• <b>Tark etgan a'zolar:</b> {stats['left_users']} ta\n"
        f"• <b>Faol a'zolar:</b> {stats['active_users']} ta\n"
        f"—————————————\n"
        f"• <b>Faol kinolar:</b> {stats['movies']} ta\n"
        f"• <b>O'chirilgan kinolar:</b> {stats['deleted_movies']} ta\n"
        f"• <b>Barcha kinolar:</b> {stats['total_movies']} ta"
    )
    set_state(message.from_user.id, lastmsg="stat")
