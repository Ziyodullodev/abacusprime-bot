# AbacusPrime — musobaqa boti

Mental arifmetika chempionatini avtomatlashtiruvchi Telegram bot va admin panel.
Talablar: [TZ.md](TZ.md).

**Holat: MVP-1 tayyor.** Ustozni ro'yxatdan o'tkazish va admin tasdiqlashi, o'quvchi qo'shish (bittalab va Excel), avtomatik yosh toifasi, noyob kod, ota-onaning kod orqali qidiruvi.

## Texnologiyalar

Python 3.12 · Django 5.2 (admin panel) · aiogram 3 (bot) · PostgreSQL · Redis (FSM) · openpyxl

## Lokal ishga tushirish

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # BOT_TOKEN va BOT_ADMIN_IDS ni to'ldiring
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed            # tashkilotchi, 14 hudud, 4 toifa, musobaqa + 3 bosqich
.venv/bin/python manage.py createsuperuser # admin panel uchun
.venv/bin/python manage.py runbot          # bot
.venv/bin/python manage.py runserver       # admin panel: http://localhost:8000/admin/
```

`DATABASE_URL` bo'sh bo'lsa SQLite ishlatiladi. `REDIS_URL` bo'sh bo'lsa, bot holatlari xotirada saqlanadi.

## Serverda (Docker)

```bash
cp .env.example .env   # DJANGO_DEBUG=false, DJANGO_SECRET_KEY, BOT_TOKEN, BOT_ADMIN_IDS, DJANGO_ALLOWED_HOSTS
docker compose up -d --build
docker compose exec web python manage.py seed
docker compose exec web python manage.py createsuperuser
```

## Testlar

```bash
.venv/bin/pytest
```

59 ta test: servislar (yosh toifasi, kod, dublikat, deadline, Excel, ota-ona, brute-force himoyasi, ustoz arizasi) va botning to'liq oqimi (Telegram'siz, soxta sessiya bilan).

## Asosiy qoidalar (kodda qayerda)

| Qoida | Joyi |
|---|---|
| Yosh toifalari (4 yosh → 5-6 istisno, 11+ toifasi 15 yoshgacha) | `apps/competitions/services/categories.py` |
| Kod formati `AP-XXXXX` (0/O, 1/I/L belgilarisiz) | `apps/competitions/services/codes.py` |
| Ro'yxat deadline / qulf | `Stage.is_list_editable()` — 1-bosqich |
| Ota-ona kod qidiruvi: 1 soatda 10 ta noto'g'ri urinish limiti | `find_student_by_code` · `CODE_LOOKUP_*` |
| Ustoz faqat o'z o'quvchilarini ko'radi va o'zgartiradi | `get_teacher_student` |

## Tuzilma

```
config/                 Django sozlamalari
apps/core/              Organizer (multi-tenant), Region, seed/runbot buyruqlari
apps/accounts/          TelegramUser, Teacher + ariza va tasdiqlash servisi
apps/competitions/      AgeCategory, Competition, Stage, Student, StageParticipant, Result, ParentLink
  services/             biznes-mantiq (botdan mustaqil, testlangan)
bot/                    aiogram: handlers, keyboards, states, middleware
tests/
```

## Admin uchun

- **Bot adminlari** (`BOT_ADMIN_IDS` yoki panelda `is_admin`) yangi ustoz arizasini botda ✅/❌ tugmasi bilan tasdiqlaydi.
- **Admin panel:** musobaqa va bosqichlar (deadline, qulf), o'quvchilar ro'yxati, hudud va toifa bo'yicha filtr, "Excel'ga yuklab olish".
- Panelda ustozni tasdiqlash ham mumkin, lekin bunda ustozga Telegram xabar bormaydi. Botdan tasdiqlash tavsiya etiladi.

## Mini App (Telegram WebApp)

Botdagi «🎮 O'yinlar» tugmasi orqali ochiladigan telefon ilovasi: Diqqat bo'limi o'yinlari
(Shulte, Ikkitalik Shulte, Reaksiya, To'g'irlash, Neyrobika), reyting, profil va musobaqa natijalari.
Dizayn games.mindskills.online uslubida (1:1 emas). Kirish Telegram imzosi orqali — parol kerak emas.
Natija tanlangan farzandga, farzand yo'q bo'lsa akkauntga yoziladi.

```bash
cd miniapp
npm install
npm run build          # natija: miniapp/dist (Django /app/ orqali beradi)
# yoki ishlab chiqish:
npm run dev            # http://localhost:5180/static/miniapp/ (API proxy → :8000)
```

- **Build'dan keyin** Django `/app/` manzilida Mini App'ni beradi; statik fayllar `/static/miniapp/` ostida.
- **Telegram faqat HTTPS qabul qiladi.** Serverda `MINIAPP_URL=https://domain/app/` ni o'rnating — shunda botda «🎮 O'yinlar» tugmasi chiqadi.
- Lokal sinash: `MINIAPP_DEV_USER_ID=<id>` bilan `runserver` — imzosiz, faqat DEBUG'da.

## Keyingi bosqichlar

- **MVP-2:** natija yuklash (Kod | Ball | Vaqt), reyting, e'lon qilish, keyingi bosqichga o'tkazish (hudud × toifa, 20%/10%, chegaradagi tenglikda hammasi o'tadi), to'lovni belgilash.
- **MVP-3:** guruhni tozalash, anti-reklama (majburiy obuna tayyor).
- **Mini App keyingi bosqich:** multiplayer (real vaqtda bellashuv), boshqa bo'limlar (Mental arifmetika, Xotira, Tez o'qish, Matematika).
