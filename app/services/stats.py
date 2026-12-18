"""Statistics queries and text builders for the admin panel (messages, movies, users)."""
import csv
import html
import io
from datetime import datetime

from app.database import fetch_all, fetch_one
from app.services.movies import decode_name as _decode_raw


def decode_name(encoded, default: str = "Film") -> str:
    return html.escape(_decode_raw(encoded, default))

USERS_PER_PAGE = 10


def type_emoji(msg_type: str) -> str:
    return {"text": "📝", "photo": "🖼", "video": "🎬"}.get(msg_type, "📎")


def _rate(sent, failed) -> float:
    sent, failed = sent or 0, failed or 0
    return (sent / (sent + failed)) * 100 if (sent + failed) > 0 else 0


def _stars(avg) -> str:
    return "⭐" * int(round(avg)) if avg else ""


def to_csv(header: list, rows: list) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def today() -> str:
    return datetime.now().strftime("%d.%m.%Y")


# ======================= Message statistics =======================
def _message_totals() -> tuple[int, int, int]:
    total = fetch_one("SELECT COUNT(*) FROM message_stats")[0]
    sent = fetch_one("SELECT SUM(sent_count) FROM message_stats")[0] or 0
    failed = fetch_one("SELECT SUM(failed_count) FROM message_stats")[0] or 0
    return total, sent, failed


def message_stats_text() -> str:
    total, total_sent, total_failed = _message_totals()
    message_types = fetch_all("""
        SELECT message_type, COUNT(*) AS count, SUM(sent_count) AS sent
        FROM message_stats GROUP BY message_type ORDER BY sent DESC""")
    top_admins = fetch_all("""
        SELECT admin_id, COUNT(*) AS count, SUM(sent_count) AS sent
        FROM message_stats GROUP BY admin_id ORDER BY sent DESC LIMIT 5""")
    recent = fetch_all("""
        SELECT id, message_type, admin_id, sent_count, failed_count, send_date, send_time
        FROM message_stats ORDER BY id DESC LIMIT 5""")
    daily = fetch_all("""
        SELECT send_date, COUNT(*) AS count, SUM(sent_count) AS sent, SUM(failed_count) AS failed
        FROM message_stats GROUP BY send_date ORDER BY send_date DESC LIMIT 7""")

    text = "<b>📊 Xabar statistikasi:</b>\n\n"
    text += f"<b>📨 Umumiy xabarlar:</b> {total} ta\n"
    text += f"<b>✅ Yuborilgan:</b> {total_sent} ta\n"
    text += f"<b>❌ Yuborilmagan:</b> {total_failed} ta\n\n"
    if message_types:
        text += "<b>📋 Xabar turlari:</b>\n"
        for msg_type, count, sent in message_types:
            text += f"{type_emoji(msg_type)} {msg_type}: {count} ta ({sent} yuborilgan)\n"
        text += "\n"
    if top_admins:
        text += "<b>👨‍💼 Eng ko'p xabar yuborgan adminlar:</b>\n"
        for admin_id, count, sent in top_admins:
            text += f"👤 {admin_id}: {count} ta xabar ({sent} yuborilgan)\n"
        text += "\n"
    if recent:
        text += "<b>🕒 Oxirgi xabarlar:</b>\n"
        for msg_id, msg_type, _admin, sent, failed, date, time in recent:
            text += f"{type_emoji(msg_type)} ID: {msg_id} | {date} {time} | +{sent} -{failed}\n"
        text += "\n"
    if daily:
        text += "<b>📅 Kunlik statistika:</b>\n"
        for date, count, sent, failed in daily:
            text += f"📆 {date}: {count} ta xabar (+{sent} -{failed})\n"
    return text


def message_stats_detailed_text() -> str:
    total, total_sent, total_failed = _message_totals()
    most_sent = fetch_one("""
        SELECT id, message_type, admin_id, sent_count, send_date
        FROM message_stats ORDER BY sent_count DESC LIMIT 1""")
    most_failed = fetch_one("""
        SELECT id, message_type, admin_id, failed_count, send_date
        FROM message_stats ORDER BY failed_count DESC LIMIT 1""")
    message_types = fetch_all("""
        SELECT message_type, COUNT(*) AS count, SUM(sent_count) AS sent, SUM(failed_count) AS failed
        FROM message_stats GROUP BY message_type ORDER BY count DESC""")
    monthly = fetch_all("""
        SELECT substr(send_date, 4, 7) AS month, COUNT(*) AS count,
               SUM(sent_count) AS sent, SUM(failed_count) AS failed
        FROM message_stats GROUP BY month
        ORDER BY CAST(substr(month, 4, 4) AS INTEGER) DESC, CAST(substr(month, 1, 2) AS INTEGER) DESC
        LIMIT 12""")

    text = "<b>📈 Batafsil xabar statistikasi:</b>\n\n"
    text += f"<b>📨 Umumiy xabarlar:</b> {total} ta\n"
    text += f"<b>✅ Yuborilgan:</b> {total_sent} ta\n"
    text += f"<b>❌ Yuborilmagan:</b> {total_failed} ta\n"
    if total > 0:
        text += f"<b>📊 Muvaffaqiyat darajasi:</b> {_rate(total_sent, total_failed):.1f}%\n\n"
    if most_sent:
        msg_id, msg_type, admin_id, sent_count, send_date = most_sent
        text += "<b>🥇 Eng ko'p yuborilgan xabar:</b>\n"
        text += f"{type_emoji(msg_type)} ID: {msg_id} | Admin: {admin_id}\n"
        text += f"📅 Sana: {send_date} | ✅ Yuborilgan: {sent_count} ta\n\n"
    if most_failed:
        msg_id, msg_type, admin_id, failed_count, send_date = most_failed
        text += "<b>⚠️ Eng ko'p yuborilmagan xabar:</b>\n"
        text += f"{type_emoji(msg_type)} ID: {msg_id} | Admin: {admin_id}\n"
        text += f"📅 Sana: {send_date} | ❌ Yuborilmagan: {failed_count} ta\n\n"
    if message_types:
        text += "<b>📋 Xabar turlari bo'yicha statistika:</b>\n"
        for msg_type, count, sent, failed in message_types:
            text += f"{type_emoji(msg_type)} {msg_type}: {count} ta | +{sent} -{failed} | {_rate(sent, failed):.1f}%\n"
        text += "\n"
    if monthly:
        text += "<b>📅 Oylik statistika:</b>\n"
        for month, count, sent, failed in monthly:
            text += f"📆 {month}: {count} ta | +{sent} -{failed} | {_rate(sent, failed):.1f}%\n"
    return text


def search_messages(query: str) -> list:
    columns = "id, message_type, admin_id, sent_count, failed_count, send_date, send_time, message_text"
    if query.isdigit():
        return fetch_all(f"SELECT {columns} FROM message_stats WHERE id = ? OR admin_id = ? ORDER BY id DESC",
                         (query, query))
    return fetch_all(f"SELECT {columns} FROM message_stats WHERE admin_id LIKE ? ORDER BY id DESC",
                     (f"%{query}%",))


def message_search_text(query: str, messages: list) -> str:
    text = f"<b>🔍 \"{html.escape(query)}\" so'rovi bo'yicha {len(messages)} ta xabar topildi:</b>\n\n"
    for i, (msg_id, msg_type, admin_id, sent, failed, date, time, body) in enumerate(messages[:10], 1):
        body = body or ""
        if len(body) > 50:
            body = body[:47] + "..."
        body = html.escape(body)
        text += f"{i}. {type_emoji(msg_type)} <b>ID:</b> {msg_id}\n"
        text += f"   👤 Admin: {admin_id}\n"
        text += f"   📅 Sana: {date} {time}\n"
        text += f"   ✅ Yuborilgan: {sent} | ❌ Yuborilmagan: {failed}\n"
        if body:
            text += f"   💬 Matn: {body}\n"
        text += "\n"
    if len(messages) > 10:
        text += f"<i>... va yana {len(messages) - 10} ta xabar</i>\n\n"
    return text


def export_messages_csv() -> tuple[bytes, int]:
    rows = fetch_all("""
        SELECT id, message_type, admin_id, sent_count, failed_count, send_date, send_time, message_text
        FROM message_stats ORDER BY id DESC""")
    out = []
    for row in rows:
        body = row[7] or ""
        if len(body) > 100:
            body = body[:97] + "..."
        out.append([*row[:7], body])
    header = ['ID', 'Xabar turi', 'Admin ID', 'Yuborilgan', 'Yuborilmagan', 'Sana', 'Vaqt', 'Xabar matni']
    return to_csv(header, out), len(rows)


# ======================= Movie statistics =======================
_MONTHLY_MOVIES = """
    SELECT substr(film_date, 4, 7) AS month, COUNT(*) AS count
    FROM data GROUP BY month
    ORDER BY CAST(substr(month, 4, 4) AS INTEGER) DESC, CAST(substr(month, 1, 2) AS INTEGER) DESC"""

_TOP_RATED = """
    SELECT d.id, d.film_name, AVG(r.rating) AS avg_rating, COUNT(r.id) AS vote_count
    FROM data d LEFT JOIN ratings r ON d.id = r.movie_id
    GROUP BY d.id HAVING vote_count > 0
    ORDER BY avg_rating DESC, vote_count DESC LIMIT ?"""

_MOST_VIEWED = """
    SELECT d.id, d.film_name, COUNT(v.id) AS view_count
    FROM data d LEFT JOIN views v ON d.id = v.movie_id
    GROUP BY d.id ORDER BY view_count DESC LIMIT ?"""

_MOVIE_FULL = """
    SELECT d.id, d.film_name, d.film_date,
           COALESCE(AVG(r.rating), 0) AS avg_rating,
           COUNT(r.id) AS vote_count,
           (SELECT COUNT(*) FROM views v WHERE v.movie_id = d.id) AS view_count
    FROM data d LEFT JOIN ratings r ON d.id = r.movie_id"""


def movie_stats_text() -> str:
    total = fetch_one("SELECT COUNT(*) FROM data")[0]
    today_count = fetch_one("SELECT COUNT(*) FROM data WHERE film_date = ?", (today(),))[0]
    top_rated = fetch_all(_TOP_RATED, (5,))
    most_viewed = fetch_all(_MOST_VIEWED, (5,))
    latest = fetch_all("SELECT id, film_name, film_date FROM data ORDER BY id DESC LIMIT 5")
    monthly = fetch_all(_MONTHLY_MOVIES + " LIMIT 6")

    text = "<b>📊 Kino statistikasi:</b>\n\n"
    text += f"<b>🎬 Umumiy kinolar:</b> {total} ta\n"
    text += f"<b>🆕 Bugun qo'shilgan:</b> {today_count} ta\n\n"
    if top_rated:
        text += "<b>⭐ Eng yuqori reytingli kinolar:</b>\n"
        for i, (movie_id, name, avg, votes) in enumerate(top_rated, 1):
            avg, votes = avg or 0, votes or 0
            text += f"{i}. <code>{movie_id}</code> - {decode_name(name)} {_stars(avg)} ({avg:.1f}/5, {votes} ovoz)\n"
        text += "\n"
    if most_viewed:
        text += "<b>👁 Eng ko'p ko'rilgan kinolar:</b>\n"
        for i, (movie_id, name, views) in enumerate(most_viewed, 1):
            text += f"{i}. <code>{movie_id}</code> - {decode_name(name)} ({views or 0} marta)\n"
        text += "\n"
    if latest:
        text += "<b>🆕 Eng so'nggi qo'shilgan kinolar:</b>\n"
        for i, (movie_id, name, date) in enumerate(latest, 1):
            text += f"{i}. <code>{movie_id}</code> - {decode_name(name)} ({date})\n"
        text += "\n"
    if monthly:
        text += "<b>📅 Oylik statistika:</b>\n"
        for month, count in monthly:
            text += f"📆 {month}: {count} ta kino\n"
    return text


def movie_stats_detailed_text() -> str:
    total = fetch_one("SELECT COUNT(*) FROM data")[0]
    rated = fetch_one("SELECT COUNT(DISTINCT movie_id) FROM ratings")[0]
    total_ratings = fetch_one("SELECT COUNT(*) FROM ratings")[0]
    avg_rating = fetch_one("SELECT AVG(rating) FROM ratings")[0] or 0
    total_views = fetch_one("SELECT COUNT(*) FROM views")[0]
    most_viewed = fetch_one(_MOST_VIEWED, (1,))
    top_rated = fetch_one(_TOP_RATED, (1,))
    monthly = fetch_all(_MONTHLY_MOVIES)

    text = "<b>📈 Batafsil kino statistikasi:</b>\n\n"
    text += f"<b>🎬 Umumiy kinolar:</b> {total} ta\n"
    text += f"<b>⭐ Reytingli kinolar:</b> {rated} ta\n"
    text += f"<b>🗳️ Umumiy reytinglar:</b> {total_ratings} ta\n"
    text += f"<b>⭐ O'rtacha reyting:</b> {avg_rating:.1f}/5\n"
    text += f"<b>👁 Umumiy ko'rishlar:</b> {total_views} marta\n\n"
    if most_viewed and most_viewed[2] > 0:
        movie_id, name, views = most_viewed
        text += "<b>👑 Eng ko'p ko'rilgan kino:</b>\n"
        text += f"<code>{movie_id}</code> - {decode_name(name)} ({views} marta)\n\n"
    if top_rated and top_rated[2]:
        movie_id, name, avg, votes = top_rated
        text += "<b>🏆 Eng yuqori reytingli kino:</b>\n"
        text += f"<code>{movie_id}</code> - {decode_name(name)} {_stars(avg)} ({avg:.1f}/5, {votes} ovoz)\n\n"
    if monthly:
        text += "<b>📅 Oylik statistika:</b>\n"
        for month, count in monthly[:12]:
            text += f"📆 {month}: {count} ta kino\n"
    return text


def search_movies_admin(query: str) -> list:
    if query.isdigit():
        return fetch_all(_MOVIE_FULL + " WHERE d.id = ? GROUP BY d.id", (query,))
    # film_name is stored base64-encoded, so match on the decoded name in Python.
    rows = fetch_all(_MOVIE_FULL + " GROUP BY d.id")
    needle = query.lower()
    return [row for row in rows if needle in decode_name(row[1], "").lower()]


def movie_search_text(query: str, movies: list) -> str:
    text = f"<b>🔍 \"{html.escape(query)}\" so'rovi bo'yicha {len(movies)} ta kino topildi:</b>\n\n"
    for i, (movie_id, name, date, avg, votes, views) in enumerate(movies[:20], 1):
        avg, votes, views = avg or 0, votes or 0, views or 0
        text += f"{i}. <code>{movie_id}</code> - {decode_name(name)}\n"
        text += f"   📅 Sana: {date}\n"
        text += f"   {_stars(avg)} Reyting: {avg:.1f}/5 ({votes} ovoz)\n"
        text += f"   👁 Ko'rishlar: {views} marta\n\n"
    if len(movies) > 20:
        text += f"<i>... va yana {len(movies) - 20} ta kino</i>\n"
    return text


def export_movies_csv() -> tuple[bytes, int]:
    rows = fetch_all(_MOVIE_FULL + " GROUP BY d.id ORDER BY d.id DESC")
    out = [[mid, _decode_raw(name), date, f"{avg or 0:.1f}", votes or 0, views or 0]
           for mid, name, date, avg, votes, views in rows]
    header = ['ID', 'Kino nomi', "Qo'shilgan sana", "O'rtacha reyting", 'Ovozlar soni', "Ko'rishlar soni"]
    return to_csv(header, out), len(rows)


# ======================= User statistics =======================
def total_user_pages() -> int:
    total = fetch_one("SELECT COUNT(*) FROM user_id")[0]
    return max(1, (total + USERS_PER_PAGE - 1) // USERS_PER_PAGE)


def users_page_text(page: int) -> str:
    total = fetch_one("SELECT COUNT(*) FROM user_id")[0]
    active = fetch_one("SELECT COUNT(*) FROM user_id WHERE sana != 'tark'")[0]
    blocked = fetch_one("SELECT COUNT(*) FROM user_id WHERE ban = '1'")[0]
    today_count = fetch_one("SELECT COUNT(*) FROM user_id WHERE sana LIKE ?", (f"{today()}%",))[0]
    offset = (page - 1) * USERS_PER_PAGE
    users = fetch_all("""
        SELECT id, sana, ban, lastmsg FROM user_id
        ORDER BY CASE WHEN sana = 'tark' THEN 2 ELSE 1 END,
                 CASE WHEN ban = '1' THEN 2 ELSE 1 END,
                 CAST(uid AS INTEGER) DESC
        LIMIT ? OFFSET ?""", (USERS_PER_PAGE, offset))

    text = "<b>👥 Foydalanuvchilar ro'yxati:</b>\n\n"
    text += f"<b>📊 Umumiy:</b> {total} ta\n"
    text += f"<b>✅ Faol:</b> {active} ta\n"
    text += f"<b>🚫 Bloklangan:</b> {blocked} ta\n"
    text += f"<b>🆕 Bugun qo'shilgan:</b> {today_count} ta\n\n"
    for i, (uid, join_date, ban, _last) in enumerate(users, offset + 1):
        status = "🚫" if ban == "1" else ("🚶‍♂️" if join_date == "tark" else "✅")
        text += f"{i}. {status} <code>{uid}</code> - {join_date}\n"
    return text


def search_users(query: str) -> list:
    return fetch_all("SELECT id, sana, ban, lastmsg FROM user_id WHERE id LIKE ?", (f"%{query}%",))


def user_search_text(query: str, users: list) -> str:
    text = f"<b>🔍 \"{html.escape(query)}\" so'rovi bo'yicha {len(users)} ta foydalanuvchi topildi:</b>\n\n"
    for i, (uid, join_date, ban, last) in enumerate(users[:50], 1):
        banned = ban == "1"
        status = "🚫" if banned else ("🚶‍♂️" if join_date == "tark" else "✅")
        text += f"{i}. {status} <code>{uid}</code> - {join_date}\n"
        if i <= 5:
            last_action = last or "Noma'lum"
            text += f"   📝 Oxirgi amal: {last_action}\n"
            text += f"   {'🚫 Bloklangan' if banned else '✅ Faol'}\n\n"
    if len(users) > 50:
        text += f"\n<i>... va yana {len(users) - 50} ta foydalanuvchi</i>\n"
    return text


def export_users_csv() -> tuple[bytes, int]:
    rows = fetch_all("SELECT id, sana, ban, lastmsg FROM user_id ORDER BY CAST(uid AS INTEGER)")
    out = [[uid, date, "Ha" if ban == "1" else "Yo'q", last or "Noma'lum"] for uid, date, ban, last in rows]
    return to_csv(['ID', "Qo'shilgan sana", 'Bloklangan', 'Oxirgi amal'], out), len(rows)


def general_stats() -> dict:
    total = fetch_one("SELECT COUNT(*) FROM user_id")[0]
    left = fetch_one("SELECT COUNT(*) FROM user_id WHERE sana = 'tark'")[0]
    movies = fetch_one("SELECT COUNT(*) FROM data")[0]
    kino, kino2 = fetch_one("SELECT kino, kino2 FROM settings WHERE id = 1")
    return {"total_users": total, "left_users": left, "active_users": total - left,
            "movies": movies, "total_movies": int(kino), "deleted_movies": int(kino2)}
