"""Admin: broadcast (copy / forward) to all users and message statistics."""
import logging

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.filters import FreeInput, IsAdmin, Step
from app.keyboards import inline, reply
from app.keyboards.reply import Btn
from app.services import stats
from app.services.broadcast import broadcast, detect_message_type, save_message_stats
from app.services.users import all_user_ids, set_state
from app.states import BotStates
from app.utils import now_str, safe_delete, safe_edit

logger = logging.getLogger(__name__)

router = Router(name="admin_messaging")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ---------------- Broadcast ----------------
@router.message(F.text.in_({Btn.POST_MESSAGE, Btn.FORWARD_MESSAGE}))
async def ask_broadcast_message(message: Message):
    await message.answer("<b>Xabaringizni yuboring:</b>", reply_markup=reply.cancel())
    step = "post_send" if message.text == Btn.POST_MESSAGE else "forward_send"
    set_state(message.from_user.id, lastmsg="post_msg", step=step)


@router.message(Step("post_send"))
async def process_post_message(message: Message, bot: Bot):
    await _broadcast_message(message, bot, forward=False)


@router.message(Step("forward_send"))
async def process_forward_message(message: Message, bot: Bot):
    await _broadcast_message(message, bot, forward=True)


async def _broadcast_message(message: Message, bot: Bot, forward: bool) -> None:
    admin_id = message.from_user.id
    set_state(admin_id, step="0")
    status = await message.answer("<b>✅ Xabar yuborish boshlandi!</b>")

    async def send(chat_id: int):
        method = bot.forward_message if forward else bot.copy_message
        return await method(chat_id=chat_id, from_chat_id=admin_id, message_id=message.message_id)

    async def progress(sent: int, failed: int, _done: int):
        await safe_edit(status, f"✅ <b>Yuborildi:</b> {sent} taga\n❌ <b>Yuborilmadi:</b> {failed} taga")

    sent, failed = await broadcast(all_user_ids(), send, progress)
    await safe_delete(status)

    message_type, file_id = detect_message_type(message)
    save_message_stats(admin_id, message_type, sent, failed, message.text or message.caption or "", file_id)

    await message.answer(
        f"💡 <b>Xabar yuborish tugatildi.\n\n</b>"
        f"✅ <b>Yuborildi:</b> {sent} taga\n"
        f"❌ <b>Yuborilmadi:</b> {failed} taga\n\n"
        f"<b>⏰ {now_str('%H:%M')} | 📆 Sana: {now_str('%d.%m.%Y')}</b>",
        reply_markup=reply.admin_main(),
    )


# ---------------- Message statistics ----------------
@router.message(F.text == Btn.MESSAGE_STATS)
async def message_statistics(message: Message):
    try:
        await message.answer(stats.message_stats_text(), reply_markup=inline.message_stats())
    except Exception as e:
        logger.error(f"Error in message_statistics: {e}")
        await message.answer(f"<b>⚠️ Xatolik yuz berdi:</b> {e}")


@router.callback_query(F.data == "refresh_message_stats")
async def refresh_message_stats_callback(callback: CallbackQuery):
    await safe_edit(callback.message, stats.message_stats_text(), reply_markup=inline.message_stats())
    await callback.answer("Statistika yangilandi!")


@router.callback_query(F.data.in_({"detailed_message_stats", "refresh_detailed_message_stats"}))
async def detailed_message_stats_callback(callback: CallbackQuery):
    await safe_edit(callback.message, stats.message_stats_detailed_text(),
                    reply_markup=inline.message_stats_detailed())
    await callback.answer("Statistika yangilandi!" if callback.data.startswith("refresh") else None)


@router.callback_query(F.data == "export_message_stats")
async def export_message_stats_callback(callback: CallbackQuery):
    await callback.answer("Xabarlar ro'yxati tayyorlanmoqda...")
    data, count = stats.export_messages_csv()
    date = stats.today()
    await callback.message.answer_document(
        BufferedInputFile(data, filename=f"message_stats_export_{date}.csv"),
        caption=f"<b>📊 Xabarlar ro'yxati</b>\n\n<b>📅 Sana:</b> {date}\n<b>📨 Jami:</b> {count} ta xabar",
    )


@router.callback_query(F.data == "search_message")
async def search_message_callback(callback: CallbackQuery, state: FSMContext):
    await callback.message.reply("<b>🔍 Qidirish uchun xabar ID raqamini yoki admin ID raqamini yuboring:</b>")
    await state.set_state(BotStates.search_message)
    await callback.answer()


@router.message(BotStates.search_message, FreeInput())
async def process_message_search(message: Message, state: FSMContext):
    query = (message.text or "").strip()
    await state.clear()
    if not query:
        await message.answer("<b>⚠️ Qidiruv so'rovini matn ko'rinishida yuboring.</b>")
        return
    messages = stats.search_messages(query)
    if not messages:
        await message.answer(f"<b>📛 \"{query}\" so'rovi bo'yicha hech qanday xabar topilmadi.</b>")
        return
    await message.answer(stats.message_search_text(query, messages),
                         reply_markup=inline.search_again("search_message", "refresh_message_stats"))
