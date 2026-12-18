"""Router registration. Order matters: the movie-code catch-all must stay last."""
from aiogram import Router

from app.handlers.admin import channels as admin_channels
from app.handlers.admin import messaging as admin_messaging
from app.handlers.admin import movie_stats as admin_movie_stats
from app.handlers.admin import movies as admin_movies
from app.handlers.admin import panel as admin_panel
from app.handlers.admin import post_builder as admin_post_builder
from app.handlers.admin import settings as admin_settings
from app.handlers.admin import users as admin_users
from app.handlers.user import commands as user_commands
from app.handlers.user import events as user_events
from app.handlers.user import menu as user_menu
from app.handlers.user import movie_code as user_movie_code
from app.handlers.user import search as user_search


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_routers(
        user_commands.router,      # /start, /help ... always win
        admin_panel.router,        # admin navigation buttons
        admin_movies.router,
        admin_movie_stats.router,
        admin_users.router,
        admin_channels.router,
        admin_messaging.router,
        admin_post_builder.router,
        admin_settings.router,
        user_menu.router,
        user_search.router,
        user_events.router,
        user_movie_code.router,    # catch-all: must be the last one
    )
    return root
