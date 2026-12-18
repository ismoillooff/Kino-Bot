"""Kino Bot entry point: python main.py"""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, ErrorEvent

from app import config
from app.database import create_database
from app.handlers import setup_routers
from app.middlewares import BotStatusMiddleware, MenuResetMiddleware
from app.services import scheduler

logger = logging.getLogger("kino_bot")


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(config.LOG_FILE, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
    )


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.outer_middleware(BotStatusMiddleware())
    dp.callback_query.outer_middleware(BotStatusMiddleware())
    dp.message.outer_middleware(MenuResetMiddleware())
    dp.include_router(setup_routers())

    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        logger.exception("Unhandled error while processing update", exc_info=event.exception)
        callback = event.update.callback_query
        if callback is not None:
            try:  # stop the button spinner (e.g. buttons on messages older than 48h)
                await callback.answer("⚠️ Xatolik yuz berdi. Qayta urinib ko'ring.")
            except Exception:
                pass
        return True

    return dp


async def main() -> None:
    config.validate()
    config.ensure_dirs()
    setup_logging()
    create_database()

    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    me = await bot.get_me()
    if not config.BOT_USERNAME:
        config.BOT_USERNAME = me.username
    logger.info(f"Starting bot @{me.username}...")

    await bot.set_my_commands([
        BotCommand(command="start", description="Botni yangilash ♻️"),
        BotCommand(command="rand", description="Tasodifiy film 🍿"),
        BotCommand(command="recommend", description="Tavsiya qilingan kinolar 🎯"),
        BotCommand(command="help", description="Bot buyruqlari 🔁"),
    ])

    dp = build_dispatcher()
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await scheduler.cancel_all()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")
