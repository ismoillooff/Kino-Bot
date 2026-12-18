"""Mandatory-subscription channels, invite links, join requests and extra links."""
import logging
from datetime import datetime
from typing import Optional

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app import config

logger = logging.getLogger(__name__)

SUBSCRIBED_STATUSES = ("creator", "administrator", "member")


# --- Channel list (data/kanal.txt) ---
def get_channels() -> list[str]:
    if not config.CHANNELS_FILE.exists():
        return []
    return [c.strip() for c in config.CHANNELS_FILE.read_text(encoding="utf-8").splitlines() if c.strip()]


def channels_file_text() -> str:
    return config.CHANNELS_FILE.read_text(encoding="utf-8") if config.CHANNELS_FILE.exists() else ""


def save_channels(channels: list[str]) -> None:
    config.CHANNELS_FILE.write_text("\n".join(channels), encoding="utf-8")


def add_channel(channel_id: str, invite_link: str) -> None:
    channels = get_channels()
    if channel_id not in channels:
        channels.append(channel_id)
    save_channels(channels)
    save_channel_link(channel_id, invite_link)


def remove_channel(channel_id: str) -> None:
    save_channels([c for c in get_channels() if c != channel_id])
    (config.LINKS_DIR / channel_id).unlink(missing_ok=True)
    (config.ZAYAVKA_DIR / channel_id).unlink(missing_ok=True)


def get_saved_link(channel_id: str) -> Optional[str]:
    path = config.LINKS_DIR / str(channel_id)
    return path.read_text(encoding="utf-8").strip() if path.exists() else None


def save_channel_link(channel_id: str, url: str) -> None:
    (config.LINKS_DIR / str(channel_id)).write_text(url, encoding="utf-8")


# --- Join requests (users who requested to join private channels count as subscribed) ---
def save_join_request(chat_id: int, user_id: int) -> None:
    with open(config.ZAYAVKA_DIR / str(chat_id), "a", encoding="utf-8") as f:
        f.write(f"{user_id}\n")


def has_join_request(channel_id: str, user_id: int) -> bool:
    path = config.ZAYAVKA_DIR / str(channel_id)
    if not path.exists():
        return False
    return str(user_id) in path.read_text(encoding="utf-8").split()


# --- Subscription checks ---
async def is_member(bot: Bot, channel: str, user_id: int) -> bool:
    member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
    status = member.status
    if status == "left" and has_join_request(channel, user_id):
        status = "member"
    return status in SUBSCRIBED_STATUSES


async def check_subscription(bot: Bot, user_id: int) -> bool:
    for channel in get_channels():
        try:
            if not await is_member(bot, channel, user_id):
                return False
        except Exception as e:
            logger.error(f"Error checking subscription: {e}")
    return True


async def get_unsubscribed_channels(bot: Bot, user_id: int) -> list[str]:
    result = []
    for channel in get_channels():
        try:
            if not await is_member(bot, channel, user_id):
                result.append(channel)
        except Exception as e:
            logger.error(f"Error checking subscription: {e}")
            result.append(channel)
    return result


async def get_channel_invite_link(bot: Bot, channel_id) -> Optional[str]:
    """Public link for public channels, join-request link for private ones."""
    try:
        chat = await bot.get_chat(channel_id)
        if chat.username:
            return f"https://t.me/{chat.username}"
        bot_member = await bot.get_chat_member(chat_id=channel_id, user_id=bot.id)
        if bot_member.status not in ("administrator", "creator"):
            return None
        try:
            invite = await bot.create_chat_invite_link(
                chat_id=channel_id,
                creates_join_request=True,
                name=f"Bot invite link {datetime.now().strftime('%Y-%m-%d')}",
            )
            return invite.invite_link
        except Exception as e:
            logger.error(f"Error creating join request link: {e}")
            try:
                return await bot.export_chat_invite_link(chat_id=channel_id)
            except Exception as e:
                logger.error(f"Error exporting invite link: {e}")
                return None
    except Exception as e:
        logger.error(f"Error in get_channel_invite_link: {e}")
        return None


async def channel_button(bot: Bot, channel: str, subscribed: bool) -> Optional[InlineKeyboardButton]:
    """Build a ✅/❌ button for a channel, creating and caching its invite link if needed."""
    try:
        chat = await bot.get_chat(channel)
        url = get_saved_link(channel)
        if not url:
            url = await get_channel_invite_link(bot, channel)
            if url:
                save_channel_link(channel, url)
            elif chat.username:
                url = f"https://t.me/{chat.username}"
            else:
                return None
        return InlineKeyboardButton(text=f"{'✅' if subscribed else '❌'} {chat.title}", url=url)
    except Exception as e:
        logger.error(f"Error creating subscription keyboard: {e}")
        return None


async def get_subscription_keyboard(bot: Bot, user_id: int) -> Optional[InlineKeyboardMarkup]:
    channels = get_channels()
    if not config.CHANNELS_FILE.exists():
        return None

    statuses: dict[str, bool] = {}
    for channel in channels:
        try:
            statuses[channel] = await is_member(bot, channel, user_id)
        except Exception as e:
            logger.error(f"Error checking subscription: {e}")
            statuses[channel] = False
    subscribed_to_any = any(statuses.values())

    keyboard = [
        [InlineKeyboardButton(text=f"{'✅' if subscribed_to_any else '❌'} {link['name']}", url=link["url"])]
        for link in get_additional_links()
    ]
    for channel in channels:
        button = await channel_button(bot, channel, statuses.get(channel, False))
        if button:
            keyboard.append([button])
    keyboard.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# --- Additional (non-checked) links shown above the channels ---
def get_additional_links() -> list[dict]:
    links = []
    if config.ADDITIONAL_LINKS_FILE.exists():
        try:
            for line in config.ADDITIONAL_LINKS_FILE.read_text(encoding="utf-8").splitlines():
                if "|" in line:
                    name, url = line.strip().split("|", 1)
                    links.append({"name": name, "url": url})
        except Exception as e:
            logger.error(f"Error reading additional links: {e}")
    return links


def save_additional_links(links: list[dict]) -> None:
    config.ADDITIONAL_LINKS_FILE.write_text(
        "".join(f"{link['name']}|{link['url']}\n" for link in links), encoding="utf-8"
    )
