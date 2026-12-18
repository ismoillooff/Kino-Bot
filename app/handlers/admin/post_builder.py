"""Admin: step-by-step post constructor (media + HTML caption + URL / Web App buttons) sent to all users."""
import logging

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.filters import FreeInput, IsAdmin
from app.keyboards import inline, reply
from app.keyboards.reply import Btn
from app.services.broadcast import broadcast, save_message_stats
from app.services.users import all_user_ids, get_user_data
from app.states import PostCreationStates
from app.utils import now_str, safe_edit

logger = logging.getLogger(__name__)

router = Router(name="admin_post_builder")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == Btn.CREATE_POST)
async def create_post_command(message: Message, state: FSMContext):
    user = get_user_data(message.from_user.id)
    if not user or user.get("lastmsg") != "messaging_management":
        return
    await state.clear()
    await message.answer(
        "<b>📝 Post yaratish boshlandi</b>\n\n"
        "<i>Eslatma: Caption matnida HTML formatini qo'llashingiz mumkin:</i>\n"
        "- <b>Qalin matn</b>: &lt;b&gt;Qalin matn&lt;/b&gt;\n"
        "- <i>Kursiv matn</i>: &lt;i&gt;Kursiv matn&lt;/i&gt;\n"
        "- <u>Tagiga chizilgan</u>: &lt;u&gt;Tagiga chizilgan&lt;/u&gt;\n"
        "- <a href='https://example.com'>Link</a>: &lt;a href='https://example.com'&gt;Link&lt;/a&gt;\n"
    )
    await message.answer("<i>Post uchun media turini tanlang:</i>", reply_markup=inline.post_media_type())


@router.callback_query(F.data.startswith("post_media_"))
async def post_media_selected(callback: CallbackQuery, state: FSMContext):
    media_type = callback.data.removeprefix("post_media_")
    await state.update_data(media_type=media_type, buttons=[])
    text = "<b>🖼 Rasm yuboring:</b>" if media_type == "photo" else "<b>🎬 Video yuboring:</b>"
    await callback.message.answer(text, reply_markup=reply.cancel())
    await state.set_state(PostCreationStates.waiting_for_media)
    await callback.answer()


@router.message(PostCreationStates.waiting_for_media, F.photo | F.video)
async def post_media_received(message: Message, state: FSMContext):
    media_type = (await state.get_data()).get("media_type")
    if media_type == "photo" and message.photo:
        await state.update_data(media_file_id=message.photo[-1].file_id)
    elif media_type == "video" and message.video:
        await state.update_data(media_file_id=message.video.file_id)
    else:
        await message.answer("<b>⚠️ Noto'g'ri media turi yuborildi. Qayta urinib ko'ring:</b>")
        return
    await message.answer("<b>📝 Post uchun matn (caption) yuboring:</b>")
    await state.set_state(PostCreationStates.waiting_for_caption)


@router.message(PostCreationStates.waiting_for_caption, F.text, FreeInput())
async def post_caption_received(message: Message, state: FSMContext):
    await state.update_data(caption=message.text)
    await message.answer(
        "<b>🔗 Postga tugma qo'shasizmi?</b>\n\n"
        "<i>Eslatma: Matnda HTML formatidagi linklar (&lt;a href='URL'&gt;TEXT&lt;/a&gt;) saqlanadi va "
        "foydalanuvchilarga yuborilganda ham link sifatida ko'rsatiladi.</i>",
        reply_markup=inline.yes_no("add_button_yes", "add_button_no"),
    )
    await state.set_state(PostCreationStates.waiting_for_link_decision)


@router.callback_query(F.data.in_({"add_button_yes", "more_buttons_yes"}))
async def ask_button_type(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("<b>🔘 Tugma turini tanlang:</b>", reply_markup=inline.post_button_type())
    await state.set_state(PostCreationStates.waiting_for_button_type)
    await callback.answer()


@router.callback_query(F.data.in_({"add_button_no", "more_buttons_no"}))
async def finish_buttons(callback: CallbackQuery, state: FSMContext):
    await show_post_preview(callback.message, state)
    await callback.answer()


@router.callback_query(F.data.startswith("button_type_"))
async def post_button_type_selected(callback: CallbackQuery, state: FSMContext):
    await state.update_data(current_button_type=callback.data.removeprefix("button_type_"))  # url | web_app
    await callback.message.answer("<b>🔤 Tugma nomini kiriting:</b>")
    await state.set_state(PostCreationStates.waiting_for_button_name)
    await callback.answer()


@router.message(PostCreationStates.waiting_for_button_name, F.text, FreeInput())
async def post_button_name_received(message: Message, state: FSMContext):
    await state.update_data(current_button_name=message.text)
    await message.answer("<b>🔗 Tugma uchun URL manzilini kiriting:</b>")
    await state.set_state(PostCreationStates.waiting_for_button_url)


@router.message(PostCreationStates.waiting_for_button_url, F.text, FreeInput())
async def post_button_url_received(message: Message, state: FSMContext):
    url = message.text.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    data = await state.get_data()
    if data.get("current_button_type") == "web_app" and not url.startswith("https://"):
        await message.answer("<b>⚠️ Web App uchun faqat https:// manzil ishlaydi. Qayta kiriting:</b>")
        return
    buttons = data.get("buttons", [])
    buttons.append({"type": data.get("current_button_type"), "name": data.get("current_button_name"), "url": url})
    await state.update_data(buttons=buttons)
    await message.answer(
        f"<b>✅ Tugma qo'shildi:</b> {data.get('current_button_name')}\n\n<b>🔄 Yana tugma qo'shasizmi?</b>",
        reply_markup=inline.yes_no("more_buttons_yes", "more_buttons_no"),
    )
    await state.set_state(PostCreationStates.waiting_for_more_buttons)


async def show_post_preview(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    keyboard = inline.post_buttons(data.get("buttons", []), with_confirm=True)
    try:
        if data.get("media_type") == "photo":
            await message.answer_photo(photo=data.get("media_file_id"), caption=data.get("caption"),
                                       reply_markup=keyboard)
        else:
            await message.answer_video(video=data.get("media_file_id"), caption=data.get("caption"),
                                       reply_markup=keyboard)
        await state.set_state(PostCreationStates.waiting_for_confirmation)
    except Exception as e:
        logger.error(f"Error showing post preview: {e}")
        await message.answer("<b>⚠️ Postni ko'rsatishda xatolik yuz berdi. Qayta urinib ko'ring.</b>\n\n"
                             f"<i>{e}</i>", reply_markup=reply.messaging())
        await state.clear()


@router.callback_query(F.data == "cancel_post")
async def cancel_post(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("<b>❌ Post yaratish bekor qilindi.</b>", reply_markup=reply.messaging())
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "send_post")
async def send_post(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    if not data.get("media_file_id"):
        await callback.answer("⚠️ Post ma'lumotlari topilmadi.", show_alert=True)
        return
    await state.clear()
    await callback.answer()

    media_type, media, caption = data.get("media_type"), data.get("media_file_id"), data.get("caption")
    keyboard = inline.post_buttons(data.get("buttons", []), with_confirm=False)
    status = await callback.message.answer("<b>✅ Post yuborish boshlandi!</b>")

    async def send(chat_id: int):
        if media_type == "photo":
            return await bot.send_photo(chat_id=chat_id, photo=media, caption=caption, reply_markup=keyboard)
        return await bot.send_video(chat_id=chat_id, video=media, caption=caption, reply_markup=keyboard,
                                    protect_content=True)

    async def progress(sent: int, failed: int, _done: int):
        await safe_edit(status, f"✅ <b>Yuborildi:</b> {sent} taga\n❌ <b>Yuborilmadi:</b> {failed} taga")

    sent, failed = await broadcast(all_user_ids(), send, progress)
    save_message_stats(callback.from_user.id, media_type or "photo", sent, failed, caption, media)
    await safe_edit(status,
                    f"💡 <b>Post yuborish tugatildi.</b>\n\n"
                    f"✅ <b>Yuborildi:</b> {sent} taga\n"
                    f"❌ <b>Yuborilmadi:</b> {failed} taga\n\n"
                    f"<b>⏰ {now_str('%H:%M')} | 📆 Sana: {now_str('%d.%m.%Y')}</b>")
    await callback.message.answer("<b>✅ Post muvaffaqiyatli yuborildi!</b>", reply_markup=reply.messaging())


@router.callback_query(F.data.in_({"cancel_post_creation", "cancel_button_add"}))
async def cancel_post_creation(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("<b>❌ Amaliyot bekor qilindi.</b>", reply_markup=reply.messaging())
    await state.clear()
    await callback.answer()
