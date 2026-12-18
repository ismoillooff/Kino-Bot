# O‘zgarishlar tarixi

Format [Keep a Changelog](https://keepachangelog.com/) ga yaqin. Versiyalar [SemVer](https://semver.org/) bo‘yicha.

## [Unreleased]

### Qo‘shildi
- `LICENSE` (MIT), `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.
- Issue va PR shablonlari, GitHub Actions’da testlar.

## [1.0.0] — 2026-12-18

Birinchi public versiya. Bir faylli eski bot modullarga bo‘lindi.

### Qo‘shildi
- Kod bo‘yicha kino, `?start=<kod>` deep link, nomi bo‘yicha qidiruv, `/rand`, `/recommend`, top ro‘yxat, 1–5 ⭐ baholash.
- Majburiy obuna: public va private kanallar, join request linklar, qo‘shimcha linklar.
- Admin panel: kino qo‘shish va kanalga e’lon, broadcast, post konstruktori, foydalanuvchilar, statistika va CSV eksport.
- Sozlamalar: `/start` matni, Time End, bot yoqish/o‘chirish, parol bilan tozalash, `.zip` zaxira nusxa.
- `.env` orqali sozlash, systemd unit, soxta Telegram sessiyasi bilan oqim testlari.

### Xavfsizlik
- Token koddan `.env` ga ko‘chirildi. Baza va `data/` repoga kiritilmaydi.
