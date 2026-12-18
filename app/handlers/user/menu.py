"""User inline menu: subscription check, recommendations, top lists, movie cards and ratings."""
import asyncio
import html

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from app.keyboards import inline
from app.keyboards.reply import cancel_search
from app.services import movies as movie_service
from app.services.channels import channel_button, check_subscription, get_unsubscribed_channels
from app.services.settings import get_kino_channel, get_reklama
from app.services.users import is_user_banned, set_state
from app.states import BotStates
from app.utils import ask_subscription, film_title, movie_caption, safe_delete, send_movie, send_start

router = Router(name="user_menu")


async def _gate(callback: CallbackQuery, bot: Bot, mark_step: bool = False, hint: bool = True) -> bool:
    """Common guard: banned users are ignored, unsubscribed users get the channel list."""
    user_id = callback.from_user.id
    if is_user_banned(user_id):
        await callback.answer()
        return False
    if not await check_subscription(bot, user_id):
        await ask_subscription(callback.message, bot, user_id, with_check_hint=hint)
        if mark_step:
            set_state(user_id, lastmsg="check_subscription", step="check_subscription")
        await callback.answer()
        return False
    return True


@router.callback_query(F.data == "check")
async def check_subscription_callback(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    await safe_delete(callback.message)

    if await check_subscription(bot, user_id):
        await send_start(callback.message, callback.from_user)
        await callback.answer()
        return

    unsubscribed = await get_unsubscribed_channels(bot, user_id)
    if not unsubscribed:
        await callback.answer("Siz barcha kanallarga a'zo bo'lgansiz! Botni qayta ishga tushiring /start",
                              show_alert=True)
        return

    keyboard = []
    for channel in unsubscribed:
        button = await channel_button(bot, channel, subscribed=False)
        if button:
            keyboard.append([button])
    keyboard.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check")])
    await callback.message.answer(
        "🚀 <b>Botdan to'liq foydalanish uchun quyidagi kanallarimizga obuna bo'ling!</b>\n\n"
        "⚠️ <i>Siz hali quyidagi kanallarga a'zo bo'lmagansiz:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
    )
    await callback.answer()


@router.callback_query(F.data == "search")
async def search_callback(callback: CallbackQuery, bot: Bot, state: FSMContext):
    if not await _gate(callback, bot):
        return
    await safe_delete(callback.message)
    await callback.message.answer("<b>🔍 Kino nomini kiriting:</b>", reply_markup=cancel_search())
    await state.set_state(BotStates.search)
    await callback.answer()


@router.callback_query(F.data == "today")
async def today_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot, mark_step=True):
        return
    movie = movie_service.get_random_movie()
    if not movie:
        await callback.message.answer("<b>📛 Hech qanday kino topilmadi!</b>")
        await callback.answer()
        return
    film_name = film_title(movie)
    await callback.message.answer("<b>🎯 Bugunlik tavsiya qilingan kino:</b>")
    await send_movie(bot, callback.from_user.id, movie, f"<b>{film_name}</b>\n\n{get_reklama()}")
    await callback.answer()


@router.callback_query(F.data == "daily_recommendation")
async def daily_recommendation_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot):
        return
    movie = movie_service.get_random_movie()
    if not movie:
        await callback.message.answer("<b>📛 Hech qanday kino topilmadi!</b>")
        await callback.answer()
        return

    movie_id = movie[movie_service.ID]
    name, info = movie_service.split_name(movie_service.decode_name(movie[movie_service.FILM_NAME]))
    name, info = html.escape(name[:200]), html.escape(info[:600])
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔎 Boshqa kodlar", url=f"https://t.me/{get_kino_channel()}")],
        [
            InlineKeyboardButton(text="↗️ Do'stlarga ulashish", url=inline.share_url(movie_id)),
            InlineKeyboardButton(text="⭐ Kinoni baholash", callback_data=f"rate_{movie_id}"),
        ],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_start")],
    ])
    caption = (f"<b>🎯 Bugunlik tavsiya:</b>\n\n"
               f"<b>🎬 Kino kodi:</b> <code>{movie_id}</code>\n\n"
               f"<b>📝 Nomi:</b> {name}\n\n"
               f"<b>ℹ️ Ma'lumot:</b> {info or 'mavjud emas'}\n\n"
               f"{get_reklama()}")
    await send_movie(bot, callback.from_user.id, movie, caption, keyboard)
    await callback.answer()


@router.callback_query(F.data == "top")
async def top_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot, mark_step=True):
        return
    movies = movie_service.get_latest_movies(10)
    if not movies:
        await callback.message.answer("<b>🏆 Top reytingdagi kinolar yo'q.</b>")
        await callback.answer()
        return
    items = [
        (movie_id, f"⭐ {movie_id} - 🎬 {movie_service.split_name(movie_service.decode_name(name, 'Kino'))[0][:50]}")
        for movie_id, name in movies
    ]
    await callback.message.answer(
        "<b>🏆 Top reytingdagi kinolar: \n\n"
        "🎬 Pasdagi tugmalardan birini tanlang va kinoni ko'rishingiz mumkin bolaid!</b>",
        reply_markup=inline.movie_list(items),
    )
    await callback.answer()


@router.callback_query(F.data == "top_rating")
async def top_rating_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot, hint=False):
        return
    movies = movie_service.get_top_rated(5)
    if not movies:
        await callback.message.answer("<b>📛 Hech qanday kino topilmadi!</b>")
        await callback.answer()
        return
    await callback.answer()
    await safe_delete(callback.message)

    for row in movies:
        movie = movie_service.get_movie(row[0])
        if not movie:
            continue
        avg = row[3] if len(row) > 3 and row[3] is not None else 0
        votes = row[4] if len(row) > 4 and row[4] is not None else 0
        rating_text = f"\n\n{'⭐' * int(round(avg))} <b>Reyting:</b> {avg:.1f}/5 ({votes} ovoz)" if avg > 0 else ""
        await send_movie(bot, callback.from_user.id, movie,
                         movie_caption(movie, "🏆 <b>Top reyting!</b>\n\n") + rating_text)
        await asyncio.sleep(1)


@router.callback_query(F.data.startswith("movie_"))
async def movie_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot, mark_step=True):
        return
    movie_id = callback.data.removeprefix("movie_")
    movie = movie_service.get_movie(movie_id)
    if not movie:
        await callback.answer(f"📛 {movie_id} kodli kino mavjud emas!", show_alert=True)
        return
    film_name = film_title(movie)
    keyboard = inline.movie(movie_id, share_text="↗️ Do'stlarga ulashish", other_text="🔎 Boshqa kodlar")
    await send_movie(bot, callback.from_user.id, movie, f"<b>{film_name}</b>\n\n{get_reklama()}", keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("rate_"))
async def rate_movie_callback(callback: CallbackQuery, bot: Bot):
    if not await _gate(callback, bot, hint=False):
        return
    movie_id = callback.data.removeprefix("rate_")
    if not movie_id.isdigit():
        await callback.answer("Kino topilmadi!", show_alert=True)
        return
    await callback.message.reply("<b>⭐ Kinoni baholang:</b>", reply_markup=inline.rating(movie_id))
    await callback.answer()


@router.callback_query(F.data.startswith("setrate_"))
async def set_rate_callback(callback: CallbackQuery):
    if is_user_banned(callback.from_user.id):
        await callback.answer()
        return
    try:
        _, movie_id, rating = callback.data.split("_")
        rating = int(rating)
        if not movie_id.isdigit() or not 1 <= rating <= 5:
            raise ValueError
    except ValueError:
        await callback.answer("Noto'g'ri baho!", show_alert=True)
        return

    if not movie_service.get_movie(movie_id):
        await callback.answer("Kino topilmadi!", show_alert=True)
        return
    avg, votes = movie_service.set_rating(movie_id, callback.from_user.id, rating)
    await safe_delete(callback.message)
    await callback.message.answer(
        f"<b>✅ Siz kinoni {'⭐' * rating} ({rating}/5) bilan baholadingiz!</b>\n\n"
        f"<b>🎬 Kino kodi:</b> {movie_id}\n"
        f"<b>📊 O'rtacha reyting:</b> {avg:.1f}/5\n"
        f"<b>👥 Jami ovozlar:</b> {votes}"
    )
    await callback.answer()


@router.callback_query(F.data == "cancel_rate")
async def cancel_rate_callback(callback: CallbackQuery):
    await safe_delete(callback.message)
    await callback.answer("Baholash bekor qilindi")


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu_callback(callback: CallbackQuery):
    if is_user_banned(callback.from_user.id):
        await callback.answer()
        return
    await safe_delete(callback.message)
    await send_start(callback.message, callback.from_user)
    await callback.answer()


@router.callback_query(F.data == "back_to_start")
async def back_to_start_callback(callback: CallbackQuery):
    await send_start(callback.message, callback.from_user, alt_keyboard=True)
    await callback.answer()
