"""Admin: movie statistics, CSV export and movie search."""
import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.filters import FreeInput, IsAdmin
from app.keyboards import inline
from app.keyboards.reply import Btn
from app.services import stats
from app.states import BotStates
from app.utils import safe_edit

logger = logging.getLogger(__name__)

router = Router(name="admin_movie_stats")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == Btn.MOVIE_STATS)
async def movie_statistics(message: Message):
    try:
        await message.answer(stats.movie_stats_text(), reply_markup=inline.movie_stats())
    except Exception as e:
        logger.error(f"Error in movie_statistics: {e}")
        await message.answer(f"<b>⚠️ Xatolik yuz berdi:</b> {e}")


@router.callback_query(F.data == "refresh_movie_stats")
async def refresh_movie_stats_callback(callback: CallbackQuery):
    await safe_edit(callback.message, stats.movie_stats_text(), reply_markup=inline.movie_stats())
    await callback.answer("Statistika yangilandi!")


@router.callback_query(F.data.in_({"detailed_stats", "refresh_detailed_stats"}))
async def detailed_stats_callback(callback: CallbackQuery):
    await safe_edit(callback.message, stats.movie_stats_detailed_text(), reply_markup=inline.movie_stats_detailed())
    await callback.answer("Statistika yangilandi!" if callback.data == "refresh_detailed_stats" else None)


@router.callback_query(F.data == "export_movies")
async def export_movies_callback(callback: CallbackQuery):
    await callback.answer("Kinolar ro'yxati tayyorlanmoqda...")
    data, count = stats.export_movies_csv()
    date = stats.today()
    await callback.message.answer_document(
        BufferedInputFile(data, filename=f"movies_export_{date}.csv"),
        caption=f"<b>📊 Kinolar ro'yxati</b>\n\n<b>📅 Sana:</b> {date}\n<b>🎬 Jami:</b> {count} ta kino",
    )


async def _ask_search(message: Message, state: FSMContext) -> None:
    await message.answer("<b>🔍 Qidirish uchun kino kodini yoki nomini yuboring:</b>")
    await state.set_state(BotStates.search_movie_admin)


@router.message(F.text == Btn.SEARCH_MOVIE)
async def search_movie_admin_button(message: Message, state: FSMContext):
    await _ask_search(message, state)


@router.callback_query(F.data == "search_movie_admin")
async def search_movie_admin_callback(callback: CallbackQuery, state: FSMContext):
    await _ask_search(callback.message, state)
    await callback.answer()


@router.message(BotStates.search_movie_admin, FreeInput())
async def process_movie_search_admin(message: Message, state: FSMContext):
    query = (message.text or "").strip()
    if len(query) < 2 and not query.isdigit():
        await message.answer("<b>⚠️ Qidirish so'rovi juda qisqa. Kamida 2 ta belgi kiriting.</b>")
        return
    movies = stats.search_movies_admin(query)
    if not movies:
        await message.answer(f"<b>📛 \"{query}\" so'rovi bo'yicha hech qanday kino topilmadi.</b>")
        return
    await message.answer(stats.movie_search_text(query, movies),
                         reply_markup=inline.search_again("search_movie_admin", "refresh_movie_stats"))
    await state.clear()
