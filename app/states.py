"""FSM state groups."""
from aiogram.fsm.state import State, StatesGroup


class BotStates(StatesGroup):
    search = State()
    clear_password = State()
    users_page = State()
    search_user = State()
    search_movie_admin = State()
    search_message = State()


class PostCreationStates(StatesGroup):
    waiting_for_media = State()
    waiting_for_caption = State()
    waiting_for_link_decision = State()
    waiting_for_button_type = State()
    waiting_for_button_name = State()
    waiting_for_button_url = State()
    waiting_for_more_buttons = State()
    waiting_for_confirmation = State()


class LinkStates(StatesGroup):
    add_link_name = State()
    add_link_url = State()
    delete_link = State()


class ChannelStates(StatesGroup):
    select_channel = State()
