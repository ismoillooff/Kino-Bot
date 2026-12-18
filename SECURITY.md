# Xavfsizlik siyosati

## Qo‘llab-quvvatlanadigan versiya

Tuzatishlar faqat `main` branchga chiqadi. Eski bir faylli versiya (`legacy/`) qo‘llab-quvvatlanmaydi va repoga kiritilmaydi.

| Versiya | Holat |
|---|---|
| `main` | ✅ tuzatishlar chiqadi |
| bir faylli eski versiya | ❌ |

## Zaiflik haqida xabar berish

Zaiflikni public issue sifatida ochmang. To‘g‘ridan-to‘g‘ri yozing:

- Telegram: [@ismoillooff](https://t.me/ismoillooff)
- Email: ismoillooff@gmail.com
- Yoki GitHub’dagi **Security → Report a vulnerability** (private advisory)

Xabarda quyidagilar bo‘lsin:

1. Muammo qaysi faylda yoki qaysi oqimda (masalan, `app/handlers/admin/settings.py`, tozalash).
2. Qanday qaytarish mumkin: qadamlar, kerak bo‘lsa test bot uchun update namunasi.
3. Ta’siri: kim nimaga erishadi (admin huquqi, foydalanuvchi ma’lumoti, kino fayllari).

Odatda 3 kun ichida javob beraman. Tuzatish chiqmaguncha tafsilotlarni oshkor qilmang. Tuzatilgach, xohlasangiz ismingizni CHANGELOG’da qayd etaman.

## Botni o‘rnatganlar uchun

Bot xavfsizligining katta qismi o‘rnatgan odamga bog‘liq:

- **Token.** `BOT_TOKEN` faqat `.env` ichida turadi, fayl huquqi `chmod 600`. Token tashqariga chiqsa, BotFather’da `/revoke` qiling va yangisini qo‘ying.
- **`.env`, `movie_bot.db`, `data/`** hech qachon commit qilinmaydi. `.gitignore` ularni chiqarib tashlaydi, lekin `git add -f` bilan majburan qo‘shmang.
- **Zaxira nusxa.** `💾 Zaxira nusxa` arxivida foydalanuvchilar ID’lari va statistikasi bor. Arxivni boshqa chatlarga yubormang.
- **Adminlar.** Qo‘shimcha adminni faqat `ADMIN_ID` egasi qo‘sha oladi. Ro‘yxatni vaqti-vaqti bilan tekshirib turing.
- **`CLEAR_PASSWORD`.** Bo‘sh qoldirsangiz tozalash o‘chiq bo‘ladi. Parol qo‘ysangiz, uzun va boshqa joyda ishlatilmagan bo‘lsin.
- **Bitta jarayon.** Bir token bilan ikkita polling jarayonini ishga tushirmang.
- **Server.** systemd unit `root` ostida ishlamasa yaxshi. Alohida foydalanuvchi oching va `User=` qatorini qo‘shing.

## Kodda nima bor

- Admin handlerlarining har biri `IsAdmin` filtri orqali o‘tadi.
- Tozalash paroli `hmac.compare_digest` bilan solishtiriladi.
- Foydalanuvchiga yuborilgan kinolar `protect_content=True` bilan ketadi, ya’ni forward va saqlash yopiq.
- Bot o‘chiq rejimida `BotStatusMiddleware` oddiy foydalanuvchi update’larini to‘xtatadi.

`protect_content` Telegram darajasidagi cheklov. U ekranni yozib olishdan to‘liq himoya qilmaydi.
