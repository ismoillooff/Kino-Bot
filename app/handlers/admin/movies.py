"""Admin: add a movie, publish it to the kino channel, notify users, delete movies."""
import html
import logging

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message

from app.filters import IsAdmin, Step
from app.keyboards import inline, reply
from app.keyboards.reply import Btn
from app.services import movies as movie_service
from app.services.broadcast import broadcast
from app.services.settings import (TEMP_KEYS, delete_temp_data, get_kino_channel, get_kino_channel_target,
                                   get_reklama, get_temp_data, save_temp_data)
from app.services.users import all_user_ids, set_state
from app.utils import PANEL_TEXT_ALT, now_str, safe_delete, safe_edit

logger = logging.getLogger(__name__)

router = Router(name="admin_movies")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _clear_flow_temp() -> None:
    for key in TEMP_KEYS:
        delete_temp_data(key)


# ---------------- Step 1-3: video, name, info ----------------
@router.message(F.text == Btn.ADD_MOVIE)
async def add_movie(message: Message):
    await message.answer("<b>🎬 Kinoni (video) yuboring:</b>", reply_markup=reply.cancel())
    set_state(message.from_user.id, step="movie")


@router.message(Step("movie"), F.video)
async def process_video(message: Message):
    video = message.video
    save_temp_data("file_id", video.file_id)
    save_temp_data("file_name", movie_service.encode(video.file_name or "movie.mp4"))
    await message.answer("<b>🎬 Kino nomini yuboring:</b>", reply_markup=reply.cancel())
    set_state(message.from_user.id, step="movie_name")


@router.message(Step("movie"))
async def process_video_invalid(message: Message):
    await message.answer("<b>⚠️ Iltimos, kinoni video ko'rinishida yuboring!</b>", reply_markup=reply.cancel())


@router.message(Step("movie_name"))
async def process_movie_name(message: Message):
    if not message.text:
        await message.answer("<b>⚠️ Kino nomini kiriting!</b>")
        return
    name = " ".join(message.text.split("\n\n"))  # a blank line separates name and info in storage
    save_temp_data("movie_name", movie_service.encode(name))
    await message.answer("<b>🎬 Kino haqida ma'lumot yuboring:</b>", reply_markup=reply.cancel())
    set_state(message.from_user.id, step="movie_info")


@router.message(Step("movie_info"))
async def process_movie_info(message: Message):
    if not message.text:
        await message.answer("<b>⚠️ Kino haqida ma'lumot kiriting!</b>")
        return
    file_id = get_temp_data("file_id")
    encoded_name = get_temp_data("movie_name")
    if not file_id or not encoded_name:
        await message.answer("<b>⚠️ Video ma'lumotlari topilmadi. Qayta urinib ko'ring.</b>")
        return

    save_temp_data("movie_info", movie_service.encode(message.text))
    full_caption = f"{movie_service.decode_name(encoded_name)}\n\n{message.text}"
    save_temp_data("film_caption", movie_service.encode(full_caption))

    await message.answer_video(
        video=file_id,
        caption=f"<b>{html.escape(full_caption[:800])}</b>\n\n<b>{get_reklama()}</b>",
        reply_markup=inline.single("🎞️ Kanalga yuborish", "channel"),
        protect_content=True,
    )
    set_state(message.from_user.id, step="0")


# ---------------- Step 4: channel post (trailer video or poster) ----------------
@router.callback_query(F.data == "channel")
async def channel_callback(callback: CallbackQuery):
    await safe_delete(callback.message)
    await callback.message.answer("<b>📝 Post uchun video yoki rasm yuboring:</b>", reply_markup=reply.cancel())
    set_state(callback.from_user.id, step="post")
    await callback.answer()


@router.message(Step("post"))
async def process_post(message: Message):
    keyboard = inline.single("✅ Yuborish", "sms")
    if message.video:
        save_temp_data("post_video", message.video.file_id)
        save_temp_data("post_type", "video")
        await message.answer_video(video=message.video.file_id, caption="<b>✅ Qabul qilindi.</b>",
                                   reply_markup=keyboard, protect_content=True)
    elif message.photo:
        photo = message.photo[-1].file_id
        save_temp_data("post_photo", photo)
        save_temp_data("post_type", "photo")
        await message.answer_photo(photo=photo, caption="<b>✅ Qabul qilindi.</b>", reply_markup=keyboard)
    else:
        await message.answer("<b>⚠️ Hatolik yuzberdi video yoki rasm yuboring!</b>")
        return
    set_state(message.from_user.id, step="0")


# ---------------- Step 5: save to DB and publish to the kino channel ----------------
@router.callback_query(F.data == "sms")
async def send_to_channel(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    film_id = get_temp_data("file_id")
    file_name = get_temp_data("file_name")
    caption_encoded = get_temp_data("film_caption")
    post_type = get_temp_data("post_type")
    media = get_temp_data("post_video" if post_type == "video" else "post_photo")

    for value, error in ((film_id, "Video ID"), (file_name, "Fayl nomi"),
                         (caption_encoded, "Kino ma'lumotlari"), (post_type, "Post turi"), (media, "Post media")):
        if not value:
            await callback.answer(f"⚠️ {error} topilmadi. Qayta urinib ko'ring.", show_alert=True)
            return

    movie_name, _ = movie_service.split_name(movie_service.decode_name(caption_encoded))
    movie_name = html.escape(movie_name)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)  # prevent double taps
    except Exception:
        pass

    # A retry after a failed channel post must reuse the already saved code.
    saved_code = get_temp_data("movie_code")
    if saved_code and saved_code.isdigit() and movie_service.get_movie(saved_code):
        code = int(saved_code)
    else:
        try:
            code = movie_service.add_movie(file_name, film_id, caption_encoded)
        except Exception as e:
            logger.error(f"send_to_channel: {e}")
            await callback.answer("⚠️ Kino kodi olinmadi. Qayta urinib ko'ring.", show_alert=True)
            return
        save_temp_data("movie_code", code)

    kino_channel = get_kino_channel()
    target = get_kino_channel_target()
    channel_keyboard = inline.channel_post(code, kino_channel)
    bot_username = (await bot.me()).username
    if post_type == "video":
        channel_caption = (f"🎬 <b>Kino nomi:</b> {movie_name}\n"
                           f"🎬 <b>Kino kodi:</b> <code>{code}</code>\n\n"
                           f"<b> ✅ Aynan shu videoni kinosi to'liq xolda @{bot_username} ga joylandi !\n\n"
                           f"⚠️ Filmni yuklab olish uchun Botimizga kiring va kodni kiriting ! \n"
                           f" 🖇️ Bot manzili: </b> @{bot_username}")
    else:
        channel_caption = (f"🎬 <b>Kino nomi:</b> {movie_name}\n"
                           f"🎬 <b>Kino kodi:</b> <code>{code}</code>\n\n"
                           f"<b> \n✅ Ushbu videoni kinosini botga joyladik \n\n"
                           f"  Botga kino kodini yuboring va kinoni yuklab oling. \n"
                           f" Bot manzili:</b> @{bot_username}")

    try:
        if post_type == "video":
            result = await bot.send_video(chat_id=target, video=media, caption=channel_caption,
                                          reply_markup=channel_keyboard, protect_content=True)
        else:
            result = await bot.send_photo(chat_id=target, photo=media, caption=channel_caption,
                                          reply_markup=channel_keyboard)
    except Exception as e:
        logger.error(f"Kanalga yuborishda xatolik: {e}")
        await callback.message.answer(
            f"<b>⚠️ Kanalga post yuborishda xatolik yuz berdi!</b> {html.escape(str(e))}\n\n"
            f"<i>Kino bazaga <code>{code}</code> kodi bilan saqlandi. Kanalni tekshirib, qayta yuboring.</i>",
            reply_markup=inline.single("✅ Qayta yuborish", "sms"))
        set_state(user_id, step="0")
        await callback.answer()
        return

    save_temp_data("channel_message_id", result.message_id)
    save_temp_data("channel_post_type", post_type)
    save_temp_data("channel_post_caption", channel_caption)
    save_temp_data("movie_name", movie_name)
    save_temp_data("movie_code", code)

    await safe_delete(callback.message)
    await callback.message.answer(
        f"✅ <b>@{kino_channel} kanaliga yuborildi! \n\n"
        f"🎬 Kino nomi: {movie_name}\n"
        f"🔢 Kino kodi: <code>{code}</code>\n\n"
        f"👀 <a href='https://t.me/{kino_channel}/{result.message_id}'>Ko'rish</a></b>\n\n"
        f"<b>🔄 Bu xabarni barcha foydalanuvchilarga ham yuborishni xohlaysizmi?</b>",
        reply_markup=inline.yes_no(f"send_to_users_{code}", "dont_send_to_users"),
    )
    set_state(user_id, step="0")
    await callback.answer()


# ---------------- Step 6: optionally notify every user ----------------
@router.callback_query(F.data.startswith("send_to_users_"))
async def send_to_users_callback(callback: CallbackQuery, bot: Bot):
    code = callback.data.removeprefix("send_to_users_")
    post_type = get_temp_data("channel_post_type")
    movie_name = html.escape(get_temp_data("movie_name") or "")
    media = get_temp_data("post_photo" if post_type == "photo" else "post_video")
    if not post_type or not movie_name or not media:
        await callback.answer("⚠️ Post ma'lumotlari topilmadi. Qayta urinib ko'ring.", show_alert=True)
        return
    await callback.answer()

    users = all_user_ids(only_not_banned=True)
    total = len(users)

    def status(sent: int, failed: int, progress: int, title: str) -> str:
        return (f"<b>{title}</b>\n\n"
                f"<b>📊 Jami foydalanuvchilar:</b> {total} ta\n"
                f"<b>✅ Yuborildi:</b> {sent} ta\n"
                f"<b>❌ Yuborilmadi:</b> {failed} ta\n"
                f"<b>🔄 Jarayon:</b> {progress}%")

    await safe_edit(callback.message, status(0, 0, 0, "✅ Xabar yuborish boshlandi!"))

    caption = (f"🎬 <b>Yangi kino qo'shildi!</b>\n\n"
               f"<b>Kino nomi:</b> {movie_name}\n"
               f"<b>Kino kodi:</b> <code>{code}</code>\n\n"
               f"<b>Kinoni ko'rish uchun tugmani bosing 👇</b>")
    keyboard = inline.watch_movie(code)

    async def send(chat_id: int):
        if post_type == "photo":
            return await bot.send_photo(chat_id=chat_id, photo=media, caption=caption, reply_markup=keyboard)
        return await bot.send_video(chat_id=chat_id, video=media, caption=caption, reply_markup=keyboard,
                                    protect_content=True)

    async def progress(sent: int, failed: int, done: int):
        await safe_edit(callback.message, status(sent, failed, round(done / total * 100),
                                                 "✅ Xabar yuborish davom etmoqda..."))

    sent, failed = await broadcast(users, send, progress)
    await safe_edit(callback.message,
                    status(sent, failed, 100, "✅ Xabar yuborish tugatildi!")
                    + f"\n\n<b>⏰ {now_str('%H:%M')} | 📆 Sana: {now_str('%d.%m.%Y')}</b>")
    _clear_flow_temp()
    await callback.message.answer(PANEL_TEXT_ALT, reply_markup=reply.admin_main())


@router.callback_query(F.data == "dont_send_to_users")
async def dont_send_to_users_callback(callback: CallbackQuery):
    _clear_flow_temp()
    await safe_edit(callback.message, "<b>✅ Xabar faqat kanalga yuborildi. Foydalanuvchilarga yuborilmadi.</b>")
    await callback.message.answer(PANEL_TEXT_ALT, reply_markup=reply.admin_main())
    await callback.answer()


# ---------------- Delete a movie ----------------
@router.message(F.text == Btn.DELETE_MOVIE)
async def delete_movie(message: Message):
    await message.answer("<b>🗑️ Kino o'chirish uchun menga kino kodini yuboring:</b>", reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="deleteMovie", step="movie-remove")


@router.message(Step("movie-remove"))
async def process_movie_delete(message: Message):
    movie_id = (message.text or "").strip()
    if movie_id.isdigit() and movie_service.delete_movie(movie_id):
        await message.answer(f"🗑️ {movie_id} <b>raqamli kino olib tashlandi!</b>")
        set_state(message.from_user.id, step="0")
    else:
        await message.answer(f"📛 {movie_id or '—'} <b>mavjud emas!</b>\n\n🔄 Qayta urinib ko'ring:")
