"""User commands: /start (with deep-link movie codes), /dev, /help, /rand, /recommend."""
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app import config
from app.keyboards import inline
from app.services import movies as movie_service
from app.services.channels import check_subscription
from app.services.users import is_user_banned, register_user, set_state
from app.utils import ask_subscription, movie_caption, now_str, send_movie, send_start

router = Router(name="user_commands")
router.message.filter(F.chat.type == "private")


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    register_user(user_id, now_str())
    if is_user_banned(user_id):
        return
    await state.clear()

    # Deep link: t.me/<bot>?start=<movie_id>
    if command.args and command.args.isdigit():
        if not await check_subscription(bot, user_id):
            await ask_subscription(message, bot, user_id)
            return
        movie = movie_service.get_movie(command.args)
        if movie:
            keyboard = inline.movie(movie[movie_service.ID], back_text="🔙 Asosiy menyu")
            await send_movie(bot, user_id, movie, movie_caption(movie), keyboard)
            set_state(user_id, lastmsg="start", step="0")
            return

    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id)
        return
    await send_start(message, message.from_user)


@router.message(Command("dev"))
async def cmd_dev(message: Message, bot: Bot):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id, with_check_hint=True)
        return
    await message.answer(
        f"👨‍💻 <b>Botimiz dasturchisi: @{config.OWNER_USERNAME}</b>\n\n"
        "<i>🤖 Sizga ham shu kabi innovatsion botlar kerak bo'lsa, bizga buyurtma berishingiz mumkin. "
        "Biz sifatli va samarali botlar yaratish bo'yicha mutaxassislarimiz!</i>\n\n"
        "<i>✨ Bizning botlarimiz yordamida ish jarayoningizni soddalashtirishingiz va "
        "samaradorlikni oshirishingiz mumkin. Sizni kutamiz!</i>",
        reply_markup=inline.dev_links(),
    )
    set_state(user_id, lastmsg="start", step="0")


@router.message(Command("help"))
async def cmd_help(message: Message, bot: Bot):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id, with_check_hint=True)
        return
    await message.answer(
        "<b>📊 Botimiz buyruqlari:</b>\n\n"
        "/start - Botni yangilash ♻️\n"
        "/rand - Tasodifiy film 🍿\n"
        "/recommend - Tavsiya qilingan kinolar 🎯\n"
        "/help - Bot buyruqlari 🔁\n\n"
        "<b>🤖 Ushbu bot orqali kinolarni osongina qidirib topishingiz va yuklab olishingiz mumkin. "
        "Kinoni yuklash uchun kino kodini yuborishingiz kerak. "
        "Barcha kino kodlari pastdagi kanalda jamlangan.</b>",
        reply_markup=inline.kino_channel_link(),
    )
    set_state(user_id, lastmsg="start", step="0")


@router.message(Command("rand"))
async def cmd_rand(message: Message, bot: Bot):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id, with_check_hint=True)
        set_state(user_id, lastmsg="check_subscription", step="check_subscription")
        return
    movie = movie_service.get_random_movie()
    if not movie:
        await message.answer("<b>📛 Hech qanday kino topilmadi!</b>")
        return
    await send_movie(bot, user_id, movie, movie_caption(movie, "🎲 <b>Tasodifiy kino!</b>\n\n"))
    set_state(user_id, lastmsg="start")


@router.message(Command("recommend"))
async def cmd_recommend(message: Message, bot: Bot):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        return
    if not await check_subscription(bot, user_id):
        await ask_subscription(message, bot, user_id, with_check_hint=True)
        return
    movies = movie_service.get_random_movies(5)
    items = []
    for movie_id, encoded in movies:
        name = movie_service.decode_name(encoded, default="")
        if name:
            items.append((movie_id, movie_service.split_name(name)[0][:60]))
    if not items:
        await message.answer("<b>📛 Tavsiya qilish uchun kinolar topilmadi!</b>")
        return
    await message.answer("<b>🎯 Sizga tavsiya qilingan kinolar:</b>", reply_markup=inline.movie_list(items, "🎬 "))
