# AbacusPrime — Texnik topshiriq (TZ) v0.1

*Holati: 2026-10-10. Tasdiqlangan qarorlar asosida tuzildi. ❓ belgisi — hali ochiq savol.*

---

## 1. Tasdiqlangan qarorlar

| # | Mavzu | Qaror |
|---|---|---|
| 1 | Yosh toifalari | **4 ta toifa:** 5-6, 7-8, 9-10, 11+. 4 yoshli bola istisno sifatida 5-6 toifasiga kiradi. 11+ toifasi 15 yoshgacha |
| 2 | Yosh | Ustoz **yoshni** kiritadi (tug'ilgan sana emas). Toifa ro'yxatga olinganda belgilanadi va butun musobaqa davomida o'zgarmaydi |
| 3 | O'quvchi kodi | Tasodifiy, taxmin qilib bo'lmaydigan kod, masalan `AP-7K3M9` |
| 4 | Ro'yxatni tahrirlash | Har bosqich oldidan muddat (deadline) qo'yiladi, undan keyin ro'yxat qulflanadi |
| 5 | Majburiy obuna | Telegram kanal: bot tekshiradi (bot kanalda admin bo'ladi). Instagram: "ulanishingiz kerak" degan xabar va havola chiqadi, lekin tekshirilmaydi |
| 6 | To'lov (2-3 bosqich) | Qo'lda to'lanadi. Admin botda yoki panelda "to'langan" deb belgilaydi |
| 7 | Multi-tenant | Bazada 1-kundan `organizer_id` bo'ladi. Boshqa tashkilotchilar uchun interfeys keyinroq ochiladi |
| 8 | Reyting | Avval **ball** (ko'pi yuqorida), ball teng bo'lsa **vaqt** (kami yuqorida) |
| 9 | Ustoz | Ustoz ro'yxatdan o'tishga ariza beradi, **admin tasdiqlaydi** |
| 10 | Ball | Ball = **to'g'ri yechilgan misollar soni**. To'g'rilik tezlikdan ustun. Misol: 3 daqiqada 100/100 to'g'ri ishlagan bola 2 daqiqada 98/100 ishlagandan yuqori turadi. Vaqt faqat ball teng bo'lganda hal qiladi |
| 11 | O'tish foizi | 20% / 10% **hudud ichida har bir yosh toifasidan alohida** hisoblanadi. Final chempioni ham har toifadan bittadan bo'ladi |
| 12 | Chegaradagi tenglik | Chegaradagi ishtirokchilarning ball va vaqti aynan bir xil bo'lsa, **hammasi o'tadi** |

## 2. Ochiq savollar

- ❓ **Birinchi real musobaqa sanasi.**

---

## 3. Rollar va huquqlar

| Rol | Huquqlar |
|---|---|
| **Superadmin** (loyiha egasi) | Hamma narsa: tashkilotchilarni qo'shish, sozlamalar |
| **Tashkilotchi-admin** | O'z musobaqasi: bosqich ochish, deadline qo'yish, ustozni tasdiqlash, to'lovni belgilash, natija yuklash, reytingni e'lon qilish, eksport |
| **Ustoz** | Faqat o'z shogirdlari: qo'shish (bittalab yoki Excel), deadlinegacha tahrirlash yoki o'chirish, statistikani ko'rish |
| **Ota-ona** | Kod orqali farzand natijasi; hudud va toifa bo'yicha reyting (ism va ball, shaxsiy ma'lumotlarsiz) |

## 4. Asosiy jarayonlar

### 4.1. Ustozni ro'yxatga olish
`/start` → "Ustozman" → F.I.Sh., telefon (kontakt tugmasi), hudud, o'quv markazi → ariza adminga boradi → admin ✅/❌ bosadi → ustozga xabar yuboriladi.

### 4.2. O'quvchi qo'shish
- **Bittalab:** F.I.Sh. → yosh → hudud (sukut bo'yicha ustozning hududi).
- **Excel:** bot shablon beradi (`F.I.Sh. | Yosh`). Ustoz to'ldirib yuboradi → bot tekshiradi → xatolar ro'yxati va "N ta qo'shildi" degan hisobot qaytaradi.
- **Validatsiya:** yosh 4–15 oralig'ida bo'lishi kerak, aks holda rad etiladi. 4 yoshlilar 5-6 toifasiga "istisno" belgisi bilan kiradi. Bir ustozda ism va yosh bir xil bo'lsa, dublikat haqida ogohlantiradi.
- Har bir o'quvchiga kod beriladi. Ustoz kodlar ro'yxatini Excel qilib yuklab olib, ota-onalarga tarqatadi.

### 4.3. Ota-ona
`/start` → majburiy obuna tekshiruvi → "Farzand natijasi" → kodni kiritadi → F.I.Sh., toifa, bosqichlar bo'yicha ball, vaqt, o'rin va "keyingi bosqichga o'tdi/o'tmadi" ko'rinadi. Kod saqlanib qoladi, keyingi safar qayta yozish shart emas. Bir ota-onaga bir nechta farzand kodi biriktirilishi mumkin.

### 4.4. Natijalar va reyting
1. Test offline (qog'ozda) o'tadi.
2. Admin Excel yuklaydi: `Kod | Ball | Vaqt (mm:ss)`.
3. Bot tekshiradi: noma'lum kod, takroriy kod, bo'sh qatorlar.
4. Reyting avtomatik hisoblanadi: hudud → toifa → (ball ↓, vaqt ↑).
5. Admin "E'lon qilish" tugmasini bosmaguncha natijalar ota-onalarga ko'rinmaydi.
6. Admin "Keyingi bosqichga o'tkazish" tugmasini bosadi → har bir (hudud × toifa) guruhidan yuqoridagi 20% (yoki 10%) belgilanadi → ota-onalar va ustozlarga xabar boradi.
   - O'tadiganlar soni = `ceil(ishtirokchilar × foiz)`. Toifada ishtirokchi bo'lsa, kamida 1 kishi o'tadi.
   - Chegaradagi ishtirokchi bilan ball va vaqti aynan teng bo'lganlarning hammasi o'tadi.
   - Natijasi kiritilmagan (kelmagan) ishtirokchi o'tmaydi.

### 4.5. To'lov (2-3 bosqich)
O'tgan ishtirokchilar ro'yxati → admin har biriga "to'landi" deb belgilaydi. Ommaviy belgilash Excel orqali ham bo'ladi. To'lamaganlar keyingi bosqich natijalari ro'yxatiga kirmaydi.

### 4.6. Guruh va kanal
- Guruhga yangi kirgan a'zo kanalga obuna bo'lmagan bo'lsa, unga yozish taqiqlanadi va "Obuna bo'ling → Tekshirish" tugmalari chiqadi.
- Kirdi-chiqdi xizmat xabarlari avtomatik o'chiriladi.
- Admin bo'lmaganlarning havola, @username va forward qilingan reklamalari o'chiriladi. Takrorlansa, a'zo mute yoki ban qilinadi.

## 5. Ma'lumotlar bazasi (dastlabki sxema)

```
Organizer(id, name, channel_id, group_id, instagram_url, is_active)
User(id, telegram_id, full_name, phone, role, organizer_id, is_approved)
Region(id, name)                                  -- 14 ta, faollari belgilanadi
AgeCategory(id, organizer_id, name, min_age, max_age, exception_min_age)
Competition(id, organizer_id, name, year, is_active)
Stage(id, competition_id, number[1..3], date, list_deadline, is_locked,
      fee, pass_percent, results_published)
Teacher(id, user_id, organizer_id, region_id, center_name)
Student(id, organizer_id, competition_id, code UNIQUE, full_name, age,
        age_category_id, region_id, teacher_id, is_age_exception)
StageParticipant(id, stage_id, student_id, is_paid, paid_marked_by,
                 status[registered|passed|eliminated])
Result(id, stage_participant_id, score, time_seconds,
       rank_in_category, entered_by, entered_at)
ParentLink(id, parent_user_id, student_id)
```

## 6. Texnologiyalar

- **Python 3.12, Django 5, PostgreSQL.** Django Admin tashkilotchi uchun panel vazifasini bajaradi.
- **aiogram 3:** bot, webhook rejimida.
- **openpyxl:** Excel import va eksport.
- **Docker Compose:** server (VPS) uchun.
- Keyinroq: diplom PDF (WeasyPrint), kundalik mashq rejimi, tashkilotchilar uchun SaaS paneli.

## 7. Bosqichlar

| Bosqich | Tarkibi | Muddat |
|---|---|---|
| MVP-1 | Loyiha skeleti, modellar, ustozni ro'yxatga olish va tasdiqlash, o'quvchi qo'shish (bittalab va Excel), kodlar, ota-onaning kod orqali qidiruvi | 2–3 hafta |
| MVP-2 | Natija yuklash, reyting, e'lon qilish, keyingi bosqichga o'tkazish, to'lovni belgilash, ustoz statistikasi, eksport | 1–2 hafta |
| MVP-3 | Majburiy obuna, guruhni tozalash, anti-reklama | ~1 hafta |
| Sinov | Real musobaqadan oldin test ma'lumotlar bilan sinab chiqish | 1 hafta |
