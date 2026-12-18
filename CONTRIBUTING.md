# Hissa qo‘shish

Bug topsangiz yoki yangi imkoniyat qo‘shmoqchi bo‘lsangiz, issue yoki pull request oching.

## Muhitni tayyorlash

```bash
git clone https://github.com/ismoillooff/Kino-Bot.git
cd Kino-Bot
python3 -m venv venv
./venv/bin/pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

Sinov uchun BotFather’dan alohida test bot oching. Ishlab turgan botning tokenini ishlatmang.

## Testlar

```bash
./venv/bin/python -m pytest -q
```

PR ochishdan oldin hamma testlar o‘tishi kerak. Yangi oqim qo‘shsangiz, `tests/test_flows.py` ga test yozing. Testlar soxta Telegram sessiyasi bilan ishlaydi, internet kerak emas.

## Kod qoidalari

- Python 3.10+, aiogram 3.
- Yangi handler `app/handlers/user/` yoki `app/handlers/admin/` ichiga tushadi. Router tartibi `app/handlers/__init__.py` da: `user/movie_code` doim oxirida qolsin, u catch-all.
- Admin handleriga `IsAdmin` filtrini qo‘yishni unutmang.
- Ma’lumot bilan ishlash `app/services/` ichida bo‘ladi, handlerda to‘g‘ridan-to‘g‘ri SQL yozmang.
- Bot matnlari o‘zbek tilida.
- `movie_bot.db` va `data/` tuzilmasini buzmang: eski versiyadan ko‘chganlar ham shu fayllar bilan ishlaydi.

## Commit va PR

- Commit xabari qisqa va nima o‘zgarganini aytsin: `Qidiruvda bo‘sh natija xabarini tuzatish`.
- Bitta PR bitta mavzu haqida bo‘lsin.
- PR tavsifida nimani o‘zgartirganingizni va qanday tekshirganingizni yozing.
- `CHANGELOG.md` dagi `Unreleased` bo‘limiga bir qator qo‘shing.

## Nima qo‘shmaslik kerak

Token, `.env`, `movie_bot.db`, `data/`, log fayllar va CSV eksportlar repoga tushmasin. Xavfsizlik bilan bog‘liq muammoni public issue’da emas, [SECURITY.md](SECURITY.md) dagi yo‘l bilan yuboring.

Hissa qo‘shish orqali kodingiz [MIT litsenziyasi](LICENSE) ostida tarqatilishiga rozi bo‘lasiz.
