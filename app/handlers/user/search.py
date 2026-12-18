"""Search movies by name with paginated results."""
import html

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from app.filters import FreeInput
from app.keyboards import inline
from app.keyboards.reply import CANCEL_SEARCH
from app.services import movies as movie_service
from app.services.channels import check_subscription
from app.services.users import is_user_banned
from app.states import BotStates
from app.utils import ask_subscription, send_start

router = Router(name="user_search")

ITEMS_PER_PAGE = 5


async def show_search_results(message: Message, results: list[dict], page: int = 0) -> None:
    total_pages = max(1, (len(results) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    page = min(max(page, 0), total_pages - 1)
    chunk = results[page * ITEMS_PER_PAGE:(page + 1) * ITEMS_PER_PAGE]
    await message.answer(
        f"<b>🎬 Qidiruv natijalari:</b> {len(results)} ta kino topildi\n\n"
        f"<i>Sahifa {page + 1}/{total_pages}</i>\n\n"
        f"<i>Kerakli kinoni tanlang:</i>",
        reply_markup=inline.search_results(chunk, page, total_pages),
    )


@router.message(BotStates.search, F.chat.type == "private", FreeInput())
async def process_search(message: Message, state: FSMContext):
    query = (message.text or "").strip()

    if query == CANCEL_SEARCH:
        await state.clear()
        await message.answer("<b>❌ Qidirish bekor qilindi!</b>", reply_markup=ReplyKeyboardRemove())
        await send_start(message, message.from_user)
        return
    if not query:
        await message.answer("<b>🔍 Kino nomini matn ko'rinishida kiriting:</b>")
        return

    results = movie_service.search_movies(query)
    if not results:
        await state.clear()
        await message.answer("<b>📛 Hech qanday kino topilmadi!</b>", reply_markup=ReplyKeyboardRemove())
        await send_start(message, message.from_user)
        return

    # Leave the search state but keep the results for pagination.
    await state.set_state(None)
    await state.update_data(search_results=results, page=0)
    await message.answer(f"<b>🔍 Qidiruv:</b> {html.escape(query)}", reply_markup=ReplyKeyboardRemove())
    await show_search_results(message, results)


@router.callback_query(F.data.startswith("search_page_"))
async def search_page_callback(callback: CallbackQuery, bot: Bot, state: FSMContext):
    user_id = callback.from_user.id
    if is_user_banned(user_id):
        await callback.answer()
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(callback.message, bot, user_id, with_check_hint=True)
        await callback.answer()
        return

    results = (await state.get_data()).get("search_results", [])
    if not results:
        await callback.answer("Qidiruv natijalari topilmadi!", show_alert=True)
        return
    page = int(callback.data.removeprefix("search_page_"))
    await state.update_data(page=page)
    await show_search_results(callback.message, results, page)
    await callback.answer()
