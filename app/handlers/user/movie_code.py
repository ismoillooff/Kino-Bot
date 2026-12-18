"""Catch-all handler: a user sends a movie code and gets the movie. Must be registered LAST."""
from aiogram import Bot, F, Router
from aiogram.types import Message

from app.services import movies as movie_service
from app.services.channels import check_subscription
from app.services.users import get_user_data, is_user_banned
from app.utils import ask_subscription, movie_caption, send_movie

router = Router(name="user_movie_code")


@router.message(F.chat.type == "private")
async def process_movie_code(message: Message, bot: Bot):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        return
    user_data = get_user_data(user_id)
    if not user_data or user_data["lastmsg"] != "start":
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id)
        return

    code = (message.text or "").strip()
    if not code.isdigit():
        await message.answer("<b>📛 Faqat raqamlardan foydalaning!</b>")
        return

    movie = movie_service.get_movie(code)
    if not movie:
        await message.answer(f"📛 {code} <b>kodli kino mavjud emas!</b>")
        return
    await send_movie(bot, user_id, movie, movie_caption(movie))
