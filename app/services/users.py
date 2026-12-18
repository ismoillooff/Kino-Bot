"""User records, steps, bans and admin list."""
from typing import Optional

from app import config
from app.database import execute, fetch_all, fetch_one


def get_admins() -> list[int]:
    admins = [config.ADMIN_ID]
    if config.ADMINS_FILE.exists():
        for line in config.ADMINS_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.isdigit() and int(line) not in admins:
                admins.append(int(line))
    return admins


def is_admin(user_id: int) -> bool:
    return user_id in get_admins()


def add_admin(admin_id: str) -> None:
    lines = _read_admin_lines()
    if admin_id not in lines:
        lines.append(admin_id)
    _write_admin_lines(lines)


def remove_admin(admin_id: str) -> bool:
    lines = _read_admin_lines()
    if admin_id not in lines:
        return False
    _write_admin_lines([line for line in lines if line != admin_id])
    return True


def _read_admin_lines() -> list[str]:
    if not config.ADMINS_FILE.exists():
        return []
    return [line.strip() for line in config.ADMINS_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_admin_lines(lines: list[str]) -> None:
    config.ADMINS_FILE.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def admins_file_text() -> str:
    return "\n".join(_read_admin_lines())


def get_user_data(user_id: int) -> Optional[dict]:
    row = fetch_one("SELECT * FROM user_id WHERE id = ?", (user_id,))
    if not row:
        return None
    return {"uid": row[0], "id": row[1], "step": row[2], "ban": row[3], "lastmsg": row[4], "sana": row[5]}


def get_user_step(user_id: int) -> Optional[str]:
    row = fetch_one("SELECT step FROM user_id WHERE id = ?", (user_id,))
    return row[0] if row else None


def update_user_step(user_id: int, step: str) -> None:
    execute("UPDATE user_id SET step = ? WHERE id = ?", (step, user_id))


def update_user_lastmsg(user_id: int, lastmsg: str) -> None:
    execute("UPDATE user_id SET lastmsg = ? WHERE id = ?", (lastmsg, user_id))


def set_state(user_id: int, lastmsg: Optional[str] = None, step: Optional[str] = None) -> None:
    """Shortcut for the frequent 'update lastmsg + step' pair."""
    if lastmsg is not None:
        update_user_lastmsg(user_id, lastmsg)
    if step is not None:
        update_user_step(user_id, step)


def register_user(user_id: int, date_time: str) -> None:
    if fetch_one("SELECT 1 FROM user_id WHERE id = ?", (user_id,)):
        execute("UPDATE user_id SET sana = ? WHERE id = ?", (date_time, user_id))
    else:
        execute("INSERT INTO user_id (id, step, sana, ban) VALUES (?, '0', ?, '0')", (user_id, date_time))


def is_user_banned(user_id: int) -> bool:
    row = fetch_one("SELECT ban FROM user_id WHERE id = ?", (user_id,))
    return bool(row and row[0] == "1")


def set_ban(target_id: str, banned: bool) -> None:
    execute("UPDATE user_id SET ban = ? WHERE id = ?", ("1" if banned else "0", target_id))


def mark_user_left(user_id) -> None:
    execute("UPDATE user_id SET sana = 'tark' WHERE id = ?", (user_id,))


def all_user_ids(only_not_banned: bool = False) -> list:
    query = "SELECT id FROM user_id WHERE ban = '0'" if only_not_banned else "SELECT id FROM user_id"
    return [row[0] for row in fetch_all(query)]
