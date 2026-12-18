<div align="center">

# KINO BOT

### Kino kodi · Majburiy obuna · Reyting · Admin panel

**aiogram 3 asosidagi Telegram bot: kod bo‘yicha video, kanal e’loni va to‘liq boshqaruv paneli**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3-26A5E4?logo=telegram&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Mode](https://img.shields.io/badge/Mode-long_polling-1EB53A)
[![Tests](https://github.com/ismoillooff/Kino-Bot/actions/workflows/tests.yml/badge.svg)](https://github.com/ismoillooff/Kino-Bot/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[@Kinochi_oka_bot](https://t.me/Kinochi_oka_bot) · [Dasturchi](https://t.me/ismoillooff)

</div>

---

## 📖 Loyiha haqida

Kino Bot foydalanuvchi yuborgan raqamli kod bo‘yicha himoyalangan (`protect_content`) videoni qaytaradi. `/start` salomlashish matni va menyuni ko‘rsatadi: nomi bo‘yicha qidirish, bugungi tavsiya va top ro‘yxat. Majburiy kanallarga obuna bo‘lmagan foydalanuvchiga avval kanallar ro‘yxati va `✅ Tekshirish` tugmasi chiqadi.

Admin kinoni bot ichida qo‘shadi: video → nom → ma’lumot → kanal posti. Bot kodni o‘zi beradi, postni kino kanaliga joylaydi va xohlansa barcha foydalanuvchilarga xabar yuboradi. Repo faqat bot kodini saqlaydi. Haqiqiy token, `movie_bot.db`, `data/` papkasi va foydalanuvchi ma’lumotlari bu public repoga kiritilmagan.

## 🧭 Mundarija

- [Imkoniyatlar](#-imkoniyatlar)
- [Arxitektura](#-arxitektura)
- [Tuzilma](#-tuzilma)
- [O‘rnatish](#-ornatish)
- [Muhit](#️-muhit)
- [Ma’lumotlar](#-malumotlar-va-chegaralar)
- [Production](#-production)
- [Tekshiruv](#-tekshiruv)
- [Hissa qo‘shish](#-hissa-qoshish)
- [Litsenziya](#-litsenziya)
- [Aloqa](#-dasturchi)

## ✨ Imkoniyatlar

| Qism | Vazifa |
|---|---|
| Foydalanuvchi | Kod bo‘yicha kino, `?start=<kod>` deep link, nomi bo‘yicha qidiruv (sahifalash bilan), `/rand`, `/recommend`, bugungi tavsiya, top ro‘yxat, 1–5 ⭐ baholash |
| Majburiy obuna | Public va private kanallar, so‘rov yuboruvchi (join request) linklar, qo‘shimcha linklar, `✅ Tekshirish` |
| Kino boshqaruvi | Qo‘shish (video → nom → ma’lumot → kanal posti), o‘chirish, admin qidiruvi, statistika va CSV eksport |
| Xabar yuborish | Copy / forward broadcast, rasm yoki video + HTML caption + URL / Web App tugmali post konstruktori, xabar statistikasi |
| Foydalanuvchilar | Sahifali ro‘yxat, ID bo‘yicha qidiruv, CSV eksport, blok / blokdan chiqarish, adminlar ro‘yxati |
| Sozlamalar | `/start` matni, Time End (yuborilgan kinoni avtomatik o‘chirish), bot yoqish / o‘chirish, parol bilan tozalash, zaxira nusxa (`.zip`) |

## 🏗 Arxitektura

```text
Telegram update ──> main.py (Dispatcher, BotStatusMiddleware)
                        │
                        ▼
              app/handlers/__init__.py   Router tartibi
                ├─ user/commands         /start, /help, /rand, /recommend, /dev
                ├─ admin/*               IsAdmin filtri bilan panel bo‘limlari
                ├─ user/menu, search     Inline menyu, qidiruv, baholash
                ├─ user/events           Join request, botni bloklash
                └─ user/movie_code       Kod bo‘yicha kino (eng oxirgi catch-all)
                        │
                        ▼
              app/services/*  ──>  movie_bot.db (SQLite) + data/ (fayl sozlamalari)
```

Admin kiritishini kutayotgan qadamlar (`Step`) va FSM holatlari panel tugmalari hamda `/buyruq`larni kiritma sifatida qabul qilmaydi: kutish paytida bosilgan tugma navigatsiya qiladi, tasodifan hammaga yuborilmaydi. Admin huquqi har bir admin routerda `IsAdmin` filtri orqali tekshiriladi.

## 📁 Tuzilma

```text
main.py                    Entry: logging, DB, Bot, Dispatcher, polling
app/config.py              .env sozlamalari va fayl yo‘llari
app/database.py            SQLite ulanish va jadvallar sxemasi
app/filters.py             IsAdmin, Step, FreeInput filtrlari
app/middlewares.py         Bot o‘chiq rejimi (texnik tanaffus)
app/utils.py               Start matni, obuna so‘rovi, kino yuborish
app/states.py              FSM holatlari
app/keyboards/             Reply va inline klaviaturalar
app/services/              users, movies, channels, settings, stats, broadcast, scheduler
app/handlers/user/         Foydalanuvchi handlerlari
app/handlers/admin/        Admin panel handlerlari
tests/                     Soxta Telegram sessiyasi bilan oqim testlari
deploy/                    systemd unit va monitoring manifesti
```

## 🚀 O‘rnatish

```bash
git clone https://github.com/ismoillooff/Kino-Bot.git
cd Kino-Bot
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp .env.example .env
chmod 600 .env
# O‘zingizning BOT_TOKEN, ADMIN_ID va CLEAR_PASSWORD qiymatlarini kiriting
./venv/bin/python main.py
```

Admin panel: botga `/panel` (yoki `/admin`, `/a`, `/p`) yuboring. Bot kino kanalida va majburiy kanallarda administrator bo‘lishi kerak.

## ⚙️ Muhit

| O‘zgaruvchi | Vazifa |
|---|---|
| `BOT_TOKEN` | BotFather tokeni; majburiy, repoda bo‘sh |
| `ADMIN_ID` | Asosiy admin Telegram ID; majburiy. Qo‘shimcha adminlarni faqat u boshqaradi |
| `BOT_USERNAME` | Bot username (`@`siz); bo‘sh bo‘lsa Telegram’dan olinadi |
| `OWNER_USERNAME` | Reklamadagi `%admin%` va `/dev` havolasi |
| `CLEAR_PASSWORD` | `🧹 Tozalash` paroli; bo‘sh bo‘lsa tozalash o‘chiq |
| `DEFAULT_KINO_CHANNEL` | Kino kanali belgilanmaganda ishlatiladigan kanal |
| `DEV_WEBAPP_URL`, `DEV_BOTS_URL` | `/dev` buyrug‘idagi havolalar |
| `DB_PATH`, `DATA_DIR` | Ixtiyoriy; standart holatda `main.py` yonida |

Haqiqiy token va parol `.env` ichida saqlanadi. Misol faylda qiymatlar bo‘sh. Bir token uchun bitta polling jarayoni ishlating.

## 🔐 Ma’lumotlar va chegaralar

- `movie_bot.db` foydalanuvchilar, kinolar, reytinglar, ko‘rishlar va xabar statistikasini saqlaydi; fayl repoga kiritilmaydi.
- `data/` majburiy kanallar, kino kanali, reklama matni, Time End va bot holati fayllarini saqlaydi. Eski bir faylli versiyaning `movie_bot.db` va `data/` papkasi o‘zgartirishsiz ishlaydi.
- `💾 Zaxira nusxa` DB snapshot va `data/` papkasini `.zip` ko‘rinishida adminga yuboradi.
- FSM holatlari xotirada (`MemoryStorage`) turadi: qayta ishga tushirishda yarim qolgan admin amallari bekor bo‘ladi, kinolar va sozlamalar saqlanib qoladi.
- Time End o‘chirish vazifalari xotirada turadi: bot qayta ishga tushsa, avval yuborilgan kinolar avtomatik o‘chirilmaydi.
- Broadcast sekundiga taxminan 20 ta xabar tezlikda yuradi; yetib bormagan foydalanuvchi `tark etgan` deb belgilanadi.

## 🌍 Production

Amaldagi unit nomi `kino-bot.service`. `deploy/systemd/` ichidagi unitning `WorkingDirectory` va `ExecStart` yo‘llarini yangi katalogga moslab o‘rnating:

```bash
sudo cp deploy/systemd/kino-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now kino-bot.service
sudo journalctl -u kino-bot.service -f
```

Unitni o‘rnatishdan oldin `.env` va virtual muhit tayyor bo‘lishi kerak. `deploy/status-manifest.json` monitoring registriga qo‘shish uchun namuna beradi. Uning mavjudligi monitoring avtomatik sozlanganini bildirmaydi.

## 🧪 Tekshiruv

```bash
./venv/bin/pip install -r requirements-dev.txt
./venv/bin/python -m pytest -q
```

Testlar haqiqiy `Dispatcher` orqali update’larni soxta Telegram sessiyasiga o‘tkazadi: `/start`, kod bo‘yicha kino, deep link, qidiruv sahifalari, baholash, kino qo‘shish va kanalga e’lon, broadcast paytida tugma bosish, bot o‘chiq rejimi va parol bilan tozalash. Telegram serveriga ulanadigan integratsiya testi e’lon qilinmaydi — alohida test botida `/start` va `/panel` oqimlarini qo‘lda tekshiring.

## 🛠 Hissa qo‘shish

Issue va PR’lar ochiq. Boshlashdan oldin [CONTRIBUTING.md](CONTRIBUTING.md) va [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) ni o‘qing. O‘zgarishlar [CHANGELOG.md](CHANGELOG.md) da yoziladi.

Zaiflik topsangiz, public issue ochmang: [SECURITY.md](SECURITY.md) da qanday xabar berish yozilgan.

## 📄 Litsenziya

[MIT](LICENSE) © 2026 Hayotbek Ismoilov. Kodni o‘zgartirib, o‘z botingizda ishlatishingiz mumkin, faqat litsenziya matni va mualliflik qatorini saqlang.

## 🤝 Dasturchi

**Hayotbek Ismoilov — Ismoillooff** · [Telegram](https://t.me/ismoillooff) · [Portfolio](https://ismoillooff.uz/uz) · [GitHub](https://github.com/ismoillooff) · [Instagram](https://instagram.com/ismoillooff)

Public manbada token, baza va foydalanuvchi ma’lumotlari saqlanmaydi.
