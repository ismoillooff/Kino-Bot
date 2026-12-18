"""End-to-end routing tests: updates go through the real dispatcher with a fake Telegram session."""
from app import config
from app.services import settings as settings_service
from app.services.users import add_admin, get_admins, get_user_data, remove_admin
from tests.conftest import ADMIN, USER, add_movie_row, callback_update, message_update



async def feed(bot, dp, update):
    await dp.feed_update(bot, update)


async def test_unregistered_user_text_does_not_crash(env):
    bot, dp, session = env
    await feed(bot, dp, message_update(USER, "salom"))
    assert session.of("SendMessage") == []


async def test_start_registers_and_shows_menu(env):
    bot, dp, session = env
    await feed(bot, dp, message_update(USER, "/start"))
    assert get_user_data(USER)["lastmsg"] == "start"
    sent = session.of("SendMessage")[-1]
    callbacks = [b.callback_data for row in sent.reply_markup.inline_keyboard for b in row]
    assert {"search", "today", "top"} <= set(callbacks)


async def test_movie_code_and_deep_link(env):
    bot, dp, session = env
    add_movie_row(7, "Avatar")
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(USER, "7"))
    video = session.of("SendVideo")[-1]
    assert video.video == "FILE7" and "Avatar" in video.caption and video.protect_content
    await feed(bot, dp, message_update(USER, "abc"))
    assert "Faqat raqamlardan" in session.of("SendMessage")[-1].text
    await feed(bot, dp, message_update(USER, "/start 7"))
    assert session.of("SendVideo")[-1].video == "FILE7"


async def test_menu_button_is_not_broadcast_while_waiting_for_post(env):
    bot, dp, session = env
    await feed(bot, dp, message_update(ADMIN, "/start"))
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(ADMIN, "/panel"))
    await feed(bot, dp, message_update(ADMIN, "✍️ Post xabar"))
    assert get_user_data(ADMIN)["step"] == "post_send"

    await feed(bot, dp, message_update(ADMIN, "📊 Statistika"))
    assert session.of("CopyMessage") == []
    assert "O'rtacha yuklanish" in session.of("SendMessage")[-1].text

    await feed(bot, dp, message_update(ADMIN, "Hammaga salom"))
    assert {c.chat_id for c in session.of("CopyMessage")} == {str(ADMIN), str(USER)} or \
        {int(c.chat_id) for c in session.of("CopyMessage")} == {ADMIN, USER}
    assert get_user_data(ADMIN)["step"] == "0"


async def test_admin_buttons_ignored_for_regular_users(env):
    bot, dp, session = env
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(USER, "📊 Statistika"))
    assert "Faqat raqamlardan" in session.of("SendMessage")[-1].text


async def test_search_flow_keeps_results_for_pagination(env):
    bot, dp, session = env
    for i in range(1, 8):
        add_movie_row(i, f"Avatar {i}")
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, callback_update(USER, "search"))
    kb = session.of("SendMessage")[-1].reply_markup
    assert kb.keyboard[0][0].text == "❌ Bekor qilish"

    await feed(bot, dp, message_update(USER, "avatar"))
    results = session.of("SendMessage")[-1]
    assert "7 ta kino topildi" in results.text
    await feed(bot, dp, callback_update(USER, "search_page_1"))
    assert "Sahifa 2/2" in session.of("SendMessage")[-1].text

    await feed(bot, dp, message_update(USER, "3"))  # back to normal mode: code works
    assert session.of("SendVideo")[-1].video == "FILE3"


async def test_rating_buttons_use_movie_id(env):
    bot, dp, session = env
    add_movie_row(5, "Matrix")
    await feed(bot, dp, message_update(USER, "/start"))
    for data in ("today", "daily_recommendation", "movie_5"):
        await feed(bot, dp, callback_update(USER, data))
        markup = session.of("SendVideo")[-1].reply_markup
        callbacks = [b.callback_data for row in markup.inline_keyboard for b in row if b.callback_data]
        assert "rate_5" in callbacks, data
    await feed(bot, dp, callback_update(USER, "rate_5"))
    await feed(bot, dp, callback_update(USER, "setrate_5_4"))
    assert "4/5" in session.of("SendMessage")[-1].text


async def test_recommend_and_top_rating(env):
    bot, dp, session = env
    add_movie_row(1, "Inception")
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(USER, "/recommend"))
    markup = session.of("SendMessage")[-1].reply_markup
    assert markup.inline_keyboard[0][0].callback_data == "movie_1"
    before = len(session.of("SendVideo"))
    await feed(bot, dp, callback_update(USER, "top_rating"))
    assert len(session.of("SendVideo")) == before + 1


async def test_add_movie_flow_and_publish(env):
    from aiogram.types import PhotoSize, Video

    bot, dp, session = env
    await feed(bot, dp, message_update(ADMIN, "/start"))
    await feed(bot, dp, message_update(ADMIN, "🎬 Kino qo'shish"))
    await feed(bot, dp, message_update(ADMIN, video=Video(file_id="VID", file_unique_id="u", width=1, height=1,
                                                          duration=1, file_name="m.mp4")))
    await feed(bot, dp, message_update(ADMIN, "Titanic"))
    await feed(bot, dp, message_update(ADMIN, "1997, drama"))
    assert "Titanic" in session.of("SendVideo")[-1].caption
    await feed(bot, dp, callback_update(ADMIN, "channel"))
    await feed(bot, dp, message_update(ADMIN, photo=[PhotoSize(file_id="PIC", file_unique_id="p", width=1,
                                                               height=1)]))
    await feed(bot, dp, callback_update(ADMIN, "sms"))
    channel_post = session.of("SendPhoto")[-1]
    assert channel_post.chat_id == f"@{config.DEFAULT_KINO_CHANNEL}" and "<code>1</code>" in channel_post.caption

    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, callback_update(ADMIN, "send_to_users_1"))
    assert any(str(p.chat_id) == str(USER) for p in session.of("SendPhoto") if p.photo == "PIC")


async def test_bot_disabled_blocks_users_not_admins(env):
    bot, dp, session = env
    settings_service.set_bot_status(False)
    await feed(bot, dp, message_update(USER, "/start"))
    assert "vaqtinchalik o'chirilgan" in session.of("SendMessage")[-1].text
    await feed(bot, dp, message_update(ADMIN, "/panel"))
    assert "Boshqaruv paneliga" in session.of("SendMessage")[-1].text
    settings_service.set_bot_status(True)


async def test_clear_requires_password(env):
    bot, dp, session = env
    add_movie_row(1, "X")
    await feed(bot, dp, message_update(ADMIN, "/start"))
    await feed(bot, dp, callback_update(ADMIN, "confirm_clear"))
    await feed(bot, dp, message_update(ADMIN, "wrong"))
    assert "Noto'g'ri parol" in session.of("SendMessage")[-1].text
    await feed(bot, dp, message_update(ADMIN, "secret-pass"))
    assert "tozalandi" in session.of("SendMessage")[-1].text


def test_admin_file_exact_removal(env):
    add_admin("123")
    add_admin("1234")
    remove_admin("123")
    assert get_admins() == [ADMIN, 1234]


async def test_html_characters_in_title_are_escaped(env):
    bot, dp, session = env
    add_movie_row(9, "Tom & Jerry <HD>", "IMDb <5")
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(USER, "9"))
    caption = session.of("SendVideo")[-1].caption
    assert "Tom &amp; Jerry &lt;HD&gt;" in caption and "IMDb &lt;5" in caption


async def test_clear_removes_ratings_and_views(env):
    from app.database import fetch_one

    bot, dp, session = env
    add_movie_row(1, "Old")
    await feed(bot, dp, message_update(USER, "/start"))
    await feed(bot, dp, message_update(USER, "1"))
    await feed(bot, dp, callback_update(USER, "setrate_1_5"))
    await feed(bot, dp, message_update(ADMIN, "/start"))
    await feed(bot, dp, callback_update(ADMIN, "confirm_clear"))
    await feed(bot, dp, message_update(ADMIN, "secret-pass"))
    assert fetch_one("SELECT COUNT(*) FROM ratings")[0] == 0
    assert fetch_one("SELECT COUNT(*) FROM views")[0] == 0


async def test_publish_retry_does_not_duplicate_movie(env):
    from app.database import fetch_one
    from app.services.movies import encode
    from app.services.settings import save_temp_data

    bot, dp, session = env
    await feed(bot, dp, message_update(ADMIN, "/start"))
    for key, value in {"file_id": "VID", "file_name": encode("m.mp4"), "film_caption": encode("A\n\nB"),
                       "post_type": "photo", "post_photo": "PIC"}.items():
        save_temp_data(key, value)
    await feed(bot, dp, callback_update(ADMIN, "sms"))
    await feed(bot, dp, callback_update(ADMIN, "sms"))  # double tap / retry
    assert fetch_one("SELECT COUNT(*) FROM data")[0] == 1


async def test_menu_button_leaves_stale_fsm_state(env):
    bot, dp, session = env
    await feed(bot, dp, message_update(ADMIN, "/start"))
    await feed(bot, dp, message_update(ADMIN, "🔍 Kino qidirish"))  # sets admin search state
    await feed(bot, dp, message_update(ADMIN, "🔴 Blocklash"))
    await feed(bot, dp, message_update(ADMIN, "12345"))
    assert "blocklandi" in session.of("SendMessage")[-1].text
