"""Service updates: channel join requests and users blocking the bot."""
from aiogram import Router
from aiogram.types import ChatJoinRequest, ChatMemberUpdated

from app.services.channels import save_join_request
from app.services.users import mark_user_left

router = Router(name="user_events")


@router.chat_join_request()
async def process_join_request(join_request: ChatJoinRequest):
    # A pending join request counts as a subscription for private channels.
    save_join_request(join_request.chat.id, join_request.from_user.id)


@router.my_chat_member()
async def process_my_chat_member(update: ChatMemberUpdated):
    if update.chat.type == "private" and update.new_chat_member.status == "kicked":
        mark_user_left(update.from_user.id)
