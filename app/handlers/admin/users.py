"""Admin: user list, search, export, blocking and admin management."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app import config
from app.filters import FreeInput, IsAdmin, Step
from app.keyboards import inline, reply
from app.keyboards.reply import Btn
from app.services import stats
from app.services.users import add_admin, admins_file_text, remove_admin, set_ban, set_state
from app.states import BotStates
from app.utils import safe_delete, safe_edit

router = Router(name="admin_users")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ---------------- Block / unblock ----------------
@router.message(F.text.in_({Btn.BLOCK, Btn.UNBLOCK}))
async def block_menu(message: Message):
    user_id = message.from_user.id
    await message.answer(f"<b>Foydalanuvchi ID raqamini kiriting:</b>\n\n<i>M-n: {user_id}</i>",
                         reply_markup=reply.cancel())
    if message.text == Btn.BLOCK:
        set_state(user_id, lastmsg="addblock", step="blocklash")
    else:
        set_state(user_id, lastmsg="deleteBlock", step="blockdanolish")


@router.message(Step("blocklash"))
async def process_block_user(message: Message):
    await _set_ban(message, banned=True)


@router.message(Step("blockdanolish"))
async def process_unblock_user(message: Message):
    await _set_ban(message, banned=False)


async def _set_ban(message: Message, banned: bool) -> None:
    target_id = (message.text or "").strip()
    if not target_id.isdigit():
        await message.answer("<b>⚠️ Faqat raqamli ID kiriting:</b>")
        return
    set_ban(target_id, banned)
    action = "blocklandi" if banned else "blockdan olindi"
    await message.answer(f"<b>✅ {target_id} {action}!</b>", reply_markup=reply.admin_main())
    set_state(message.from_user.id, step="0")


# ---------------- User list with pagination ----------------
@router.message(F.text == Btn.USERS_LIST)
async def users_list(message: Message, state: FSMContext):
    total_pages = stats.total_user_pages()
    await message.answer(stats.users_page_text(1), reply_markup=inline.users_page(1, total_pages))
    await state.set_state(BotStates.users_page)
    await state.update_data(current_page=1, total_pages=total_pages)


async def _show_page(callback: CallbackQuery, state: FSMContext, page: int, notice: str | None = None) -> None:
    total_pages = stats.total_user_pages()
    if page < 1:
        await callback.answer("Bu birinchi sahifa!")
        return
    if page > total_pages:
        await callback.answer("Bu oxirgi sahifa!")
        return
    await safe_edit(callback.message, stats.users_page_text(page), reply_markup=inline.users_page(page, total_pages))
    await state.update_data(current_page=page, total_pages=total_pages)
    await callback.answer(notice)


@router.callback_query(F.data.startswith("users_page_next_") | F.data.startswith("users_page_prev_"))
async def users_pagination_callback(callback: CallbackQuery, state: FSMContext):
    await _show_page(callback, state, int(callback.data.rsplit("_", 1)[1]))


@router.callback_query(F.data.startswith("refresh_users_"))
async def refresh_users_callback(callback: CallbackQuery, state: FSMContext):
    await _show_page(callback, state, int(callback.data.rsplit("_", 1)[1]), "Ro'yxat yangilandi!")


@router.callback_query(F.data == "users_page_current")
async def users_page_current(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data == "export_users")
async def export_users_callback(callback: CallbackQuery):
    await callback.answer("Foydalanuvchilar ro'yxati tayyorlanmoqda...")
    data, count = stats.export_users_csv()
    date = stats.today()
    await callback.message.answer_document(
        BufferedInputFile(data, filename=f"users_export_{date}.csv"),
        caption=f"<b>📊 Foydalanuvchilar ro'yxati</b>\n\n<b>📅 Sana:</b> {date}\n"
                f"<b>👥 Jami:</b> {count} ta foydalanuvchi",
    )


@router.callback_query(F.data == "search_user")
async def search_user_callback(callback: CallbackQuery, state: FSMContext):
    await callback.message.reply("<b>🔍 Qidirish uchun foydalanuvchi ID raqamini yuboring:</b>")
    await state.set_state(BotStates.search_user)
    await callback.answer()


@router.message(BotStates.search_user, FreeInput())
async def process_user_search(message: Message, state: FSMContext):
    query = (message.text or "").strip()
    if len(query) < 3:
        await message.answer("<b>⚠️ Qidirish so'rovi juda qisqa. Kamida 3 ta belgi kiriting.</b>")
        return
    users = stats.search_users(query)
    if not users:
        await message.answer(f"<b>📛 \"{query}\" so'rovi bo'yicha hech qanday foydalanuvchi topilmadi.</b>")
        return
    await message.answer(stats.user_search_text(query, users),
                         reply_markup=inline.search_again("search_user", "refresh_users_1", "👥 Ro'yxatga qaytish"))
    await state.clear()


# ---------------- Admins ----------------
@router.message(F.text == Btn.ADMINS)
async def admins_menu(message: Message):
    await message.answer("<b>👇🏻 Quyidagilardan birini tanlang:</b>", reply_markup=inline.admins_menu())
    set_state(message.from_user.id, lastmsg="admins")


@router.callback_query(F.data == "admins")
async def admins_callback(callback: CallbackQuery):
    await safe_delete(callback.message)
    await callback.message.answer("<b>👇🏻 Quyidagilardan birini tanlang:</b>", reply_markup=inline.admins_menu())
    set_state(callback.from_user.id, lastmsg="admins")
    await callback.answer()


def _admins_text() -> str:
    return f"<b>👮 Adminlar ro'yxati:</b>\n\n<code>{config.ADMIN_ID}</code> (asosiy)\n{admins_file_text()}"


@router.callback_query(F.data == "list-admin")
async def list_admins_callback(callback: CallbackQuery):
    await safe_edit(callback.message, _admins_text(), reply_markup=inline.back_to("admins"))
    await callback.answer()


@router.message(F.text == Btn.LIST_ADMINS)
async def list_admins_button(message: Message):
    await message.answer(_admins_text())


async def _ask_admin_id(message: Message, user_id: int, step: str) -> None:
    await message.answer("<b>Kerakli iD raqamni kiriting:</b>", reply_markup=reply.cancel())
    set_state(user_id, step=step)


@router.callback_query(F.data.in_({"add-admin", "remove"}))
async def admin_change_callback(callback: CallbackQuery):
    await safe_delete(callback.message)
    await _ask_admin_id(callback.message, callback.from_user.id,
                        "add-admin" if callback.data == "add-admin" else "remove-admin")
    await callback.answer()


@router.message(F.text.in_({Btn.ADD_ADMIN, Btn.REMOVE_ADMIN}))
async def admin_change_button(message: Message):
    await _ask_admin_id(message, message.from_user.id,
                        "add-admin" if message.text == Btn.ADD_ADMIN else "remove-admin")


@router.message(Step("add-admin"))
async def process_add_admin(message: Message):
    await _change_admin(message, add=True)


@router.message(Step("remove-admin"))
async def process_remove_admin(message: Message):
    await _change_admin(message, add=False)


async def _change_admin(message: Message, add: bool) -> None:
    user_id = message.from_user.id
    if user_id != config.ADMIN_ID:
        await message.answer("<b>⚠️ Adminlarni faqat asosiy admin boshqara oladi.</b>",
                             reply_markup=reply.admin_main())
        set_state(user_id, step="0")
        return
    admin_id = (message.text or "").strip()
    if not admin_id.isdigit() or int(admin_id) == config.ADMIN_ID:
        await message.answer("<b>Kerakli iD raqamni kiriting:</b>")
        return
    if add:
        add_admin(admin_id)
        text = f"✅ <b>{admin_id} endi bot admini.</b>"
    else:
        remove_admin(admin_id)
        text = f"✅ <b>{admin_id} endi botda admin emas.</b>"
    await message.answer(text, reply_markup=reply.admin_main())
    set_state(user_id, step="0")
