"""Admin: mandatory channels, kino channel, ads text and extra links."""
import html
import logging
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

from app import config
from app.filters import FreeInput, IsAdmin, Step
from app.keyboards import reply
from app.keyboards.reply import Btn
from app.services import channels as channel_service
from app.services.settings import set_kino_channel, set_reklama
from app.services.users import set_state
from app.states import ChannelStates, LinkStates

logger = logging.getLogger(__name__)

router = Router(name="admin_channels")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

FORWARD_HINT = "<b>Majbur obuna ulamoqchi bo'lgan kanaldan (forward) shaklida habar olib yuboring.</b>"


@router.message(F.text == Btn.CHANNELS_OLD)
async def channels_menu(message: Message):
    await message.answer(f"<b>🔰 Kanallar bo'limi:\n🆔 Admin: {message.from_user.id}</b>",
                         reply_markup=reply.channels())
    set_state(message.from_user.id, lastmsg="channels")


# ---------------- Add a mandatory channel ----------------
@router.message(F.text == Btn.ADD_CHANNEL)
async def add_channel(message: Message):
    await message.answer(FORWARD_HINT, reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="channelsAdd", step="channel-add")


def _forwarded_channel_id(message: Message):
    origin = message.forward_origin
    if origin is not None and getattr(origin, "chat", None) is not None:
        return origin.chat.id
    text = (message.text or "").strip()
    # Fallback: allow sending @username or -100... id directly.
    if text.startswith("@") or text.lstrip("-").isdigit():
        return text
    return None


@router.message(Step("channel-add"))
async def process_channel_add(message: Message, bot: Bot):
    channel_id = _forwarded_channel_id(message)
    if channel_id is None:
        await message.answer(FORWARD_HINT, reply_markup=reply.cancel())
        return
    try:
        chat = await bot.get_chat(channel_id)
        bot_member = await bot.get_chat_member(chat_id=chat.id, user_id=bot.id)
        if bot_member.status not in ("administrator", "creator"):
            await message.answer("<b>⚠️ Bot ushbu kanalda admin emas</b>", reply_markup=reply.cancel())
            return

        invite_link = None
        if chat.username:
            invite_link = f"https://t.me/{chat.username}"
        else:
            if getattr(bot_member, "can_invite_users", False):
                try:
                    result = await bot.create_chat_invite_link(
                        chat_id=chat.id, creates_join_request=True,
                        name=f"Bot invite link {datetime.now().strftime('%Y-%m-%d')}",
                    )
                    invite_link = result.invite_link
                except Exception as e:
                    logger.error(f"Error creating join request link: {e}")
            if not invite_link:
                try:
                    invite_link = await bot.export_chat_invite_link(chat_id=chat.id)
                except Exception as e:
                    logger.error(f"Error exporting invite link: {e}")

        if not invite_link:
            await message.answer("<b>⚠️ Kanal uchun link yaratib bo'lmadi. Kanal sozlamalarini tekshiring.</b>",
                                 reply_markup=reply.cancel())
            return

        channel_service.add_channel(str(chat.id), invite_link)
        await message.answer(f"<b>✅ {chat.title} kanali qo'shildi!</b>\n\n<b>Kanal linki:</b> {invite_link}",
                             reply_markup=reply.admin_main())
        set_state(message.from_user.id, step="0")
    except Exception as e:
        await message.answer(f"<b>⚠️ Xatolik yuz berdi: {e}</b>")


# ---------------- Remove a mandatory channel ----------------
@router.message(F.text == Btn.REMOVE_CHANNEL)
async def remove_channel_info(message: Message):
    await message.answer(
        f"<b>👨🏻‍💻 Kechirasiz xurmatli admin bu bolim faqat @{config.OWNER_USERNAME} da ishlaydi agar brin kanalni "
        f"majburiy azolik uchun ulash taklifingiz bolsa @{config.OWNER_USERNAME} ga murojat qiling </b>\n\n"
        f"<i>Kerakli bo'limni tanlang:</i>",
        reply_markup=reply.admin_main(),
    )
    set_state(message.from_user.id, lastmsg="panel", step="0")


@router.message(F.text == Btn.REMOVE_CHANNEL_HIDDEN)
async def remove_channels(message: Message, bot: Bot, state: FSMContext):
    channels = channel_service.get_channels()
    if not channels:
        await message.answer("<b>⚠️ Hech qanday kanal topilmadi!</b>", reply_markup=reply.channels())
        return
    rows = []
    for channel in channels:
        try:
            title = (await bot.get_chat(channel)).title
        except Exception as e:
            logger.error(f"Error getting channel info: {e}")
            title = "Kanal"
        rows.append([KeyboardButton(text=f"🗑 {title} ({channel})")])
    rows.append([KeyboardButton(text=Btn.BACK)])
    await message.answer("<b>🔶 O'chirmoqchi bo'lgan kanalni tanlang:</b>",
                         reply_markup=ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True))
    await state.update_data(channels=channels)
    await state.set_state(ChannelStates.select_channel)


@router.message(ChannelStates.select_channel, FreeInput())
async def process_channel_selection(message: Message, bot: Bot, state: FSMContext):
    text = message.text or ""
    if not text.startswith("🗑 ") or "(" not in text:
        await message.answer("<b>⚠️ Iltimos, ro'yxatdan kanalni tanlang!</b>")
        return
    channel_id = text.rsplit("(", 1)[-1].rstrip(")")
    if channel_id not in (await state.get_data()).get("channels", []):
        await message.answer("<b>⚠️ Tanlangan kanal ro'yxatda topilmadi!</b>")
        return

    channel_service.remove_channel(channel_id)
    try:
        channel_name = f"{(await bot.get_chat(channel_id)).title} ({channel_id})"
    except Exception:
        channel_name = channel_id
    await message.answer(f"<b>✅ Kanal \"{channel_name}\" muvaffaqiyatli o'chirildi!</b>",
                         reply_markup=reply.channels())
    await state.clear()
    set_state(message.from_user.id, lastmsg="channels", step="0")


@router.message(F.text == Btn.MANDATORY)
async def show_channels(message: Message):
    text = "<b>🟩 Majburish a'zolik kanallari:</b>\n\n"
    channels_text = channel_service.channels_file_text()
    if channels_text:
        text += f"{channels_text}\n\n"
    links = channel_service.get_additional_links()
    if links:
        text += "<b>🔗 Qo'shimcha linklar:</b>\n\n"
        text += "".join(f"{i}. <b>{link['name']}</b>: {link['url']}\n" for i, link in enumerate(links, 1))
    await message.answer(text, reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="channels")


# ---------------- Kino channel and ads ----------------
@router.message(F.text == Btn.KINO_CHANNEL)
async def set_movie_channel(message: Message):
    await message.answer(f"<b>💡 Kino kanal havolasini yuboring!\n\nNa'muna: @{config.OWNER_USERNAME} </b>",
                         reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="movie_chan", step="movie_chan")


@router.message(Step("movie_chan"))
async def process_movie_channel(message: Message, bot: Bot):
    channel = (message.text or "").strip()
    if not channel:
        await message.answer("<b>💡 Kino kanal havolasini matn ko'rinishida yuboring!</b>")
        return
    if channel.startswith("https://t.me/"):
        channel = "@" + channel.removeprefix("https://t.me/").strip("/")
    try:
        chat = await bot.get_chat(channel)
        set_kino_channel(chat.username or str(chat.id))
        await message.answer(f"<b>✅ {channel} ({str(chat.id).replace('-100', '')}) ga o'zgartirildi.</b>",
                             reply_markup=reply.admin_main())
        set_state(message.from_user.id, step="0")
    except Exception as e:
        await message.answer(f"<b>⚠️ Xatolik yuz berdi: {e}</b>")


@router.message(F.text == Btn.ADS)
async def set_ads(message: Message):
    await message.answer("<b>📈 Reklamani yuboring!\n\nNa'muna:</b> <pre>@%kino% kanali uchun maxsus joylandi!</pre>",
                         reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="ads_set", step="ads_set")


@router.message(Step("ads_set"))
async def process_ads(message: Message):
    if not message.text:
        await message.answer("<b>📈 Reklamani matn ko'rinishida yuboring!</b>")
        return
    set_reklama(message.text)
    await message.answer(f"<b>✅ {html.escape(message.text)} ga o'zgartirildi.</b>", reply_markup=reply.admin_main())
    set_state(message.from_user.id, step="0")


# ---------------- Extra links ----------------
@router.message(F.text == Btn.ADD_LINK)
async def add_link_command(message: Message, state: FSMContext):
    await message.answer("<b>🔗 Link qo'shish</b>\n\nLink nomini kiriting (foydalanuvchilarga ko'rinadigan nom):",
                         reply_markup=reply.cancel())
    set_state(message.from_user.id, lastmsg="add_link")
    await state.set_state(LinkStates.add_link_name)


@router.message(LinkStates.add_link_name, FreeInput())
async def process_link_name(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("<b>⚠️ Link nomini matn ko'rinishida kiriting:</b>")
        return
    await state.update_data(link_name=message.text.replace("|", " "))
    await message.answer(f"<b>🔗 \"{message.text}\" uchun URL manzilini kiriting:</b>\n\n"
                         "Masalan: https://t.me/example_channel", reply_markup=reply.cancel())
    await state.set_state(LinkStates.add_link_url)


@router.message(LinkStates.add_link_url, FreeInput())
async def process_link_url(message: Message, state: FSMContext):
    url = (message.text or "").strip()
    if not url:
        await message.answer("<b>⚠️ URL manzilini kiriting:</b>")
        return
    if url.startswith("t.me/"):
        url = f"https://{url}"
    elif not url.startswith(("http://", "https://")):
        url = f"https://t.me/{url.lstrip('@')}"

    name = (await state.get_data()).get("link_name")
    links = channel_service.get_additional_links()
    links.append({"name": name, "url": url})
    channel_service.save_additional_links(links)

    await message.answer(f"<b>✅ Link muvaffaqiyatli qo'shildi!</b>\n\n<b>Nomi:</b> {name}\n<b>URL:</b> {url}",
                         reply_markup=reply.channels())
    await state.clear()
    set_state(message.from_user.id, lastmsg="channels", step="0")


@router.message(F.text == Btn.DELETE_LINK)
async def delete_link_command(message: Message, state: FSMContext):
    links = channel_service.get_additional_links()
    if not links:
        await message.answer("<b>⚠️ Hech qanday link topilmadi!</b>", reply_markup=reply.channels())
        return
    text = "<b>🔗 Mavjud linklar:</b>\n\n"
    text += "".join(f"{i}. <b>{link['name']}</b>: {link['url']}\n" for i, link in enumerate(links, 1))
    text += "\n<b>O'chirmoqchi bo'lgan link raqamini yuboring:</b>"
    await message.answer(text, reply_markup=reply.cancel())
    await state.update_data(links=links)
    set_state(message.from_user.id, lastmsg="delete_link")
    await state.set_state(LinkStates.delete_link)


@router.message(LinkStates.delete_link, FreeInput())
async def process_delete_link(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("<b>⚠️ Iltimos, faqat raqam kiriting!</b>\n\nO'chirmoqchi bo'lgan link raqamini yuboring:",
                             reply_markup=reply.cancel())
        return
    links = (await state.get_data()).get("links", [])
    index = int(text) - 1
    if not 0 <= index < len(links):
        await message.answer(f"<b>⚠️ Noto'g'ri raqam! 1 dan {len(links)} gacha raqam kiriting.</b>",
                             reply_markup=reply.cancel())
        return
    link = links.pop(index)
    channel_service.save_additional_links(links)
    await message.answer(f"<b>✅ Link muvaffaqiyatli o'chirildi!</b>\n\n<b>Nomi:</b> {link['name']}\n"
                         f"<b>URL:</b> {link['url']}", reply_markup=reply.channels())
    await state.clear()
    set_state(message.from_user.id, lastmsg="channels", step="0")
