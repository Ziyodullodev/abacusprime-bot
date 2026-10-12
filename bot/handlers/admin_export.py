from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from django.utils import timezone

from apps.competitions.services import excel
from apps.competitions.services import students as svc
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer
from bot import keyboards, texts
from bot.callbacks import ExportCb
from bot.filters import IsAdmin
from bot.utils import db, safe_edit

router = Router(name="admin_export")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == texts.BTN_ADMIN_EXPORT)
async def export_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(texts.EXPORT_CHOOSE, reply_markup=keyboards.export_menu())


@router.callback_query(ExportCb.filter(F.kind == "menu"))
async def export_back(callback: CallbackQuery):
    await safe_edit(callback.message, texts.EXPORT_CHOOSE, keyboards.export_menu())
    await callback.answer()


@router.callback_query(ExportCb.filter(F.kind == "categories"))
async def export_categories(callback: CallbackQuery, organizer: Organizer):
    categories = await db(svc.age_categories)(organizer)
    await safe_edit(callback.message, texts.EXPORT_CATEGORY, keyboards.export_categories(categories))
    await callback.answer()


@router.callback_query(ExportCb.filter(F.kind == "students"))
async def export_students(callback: CallbackQuery, callback_data: ExportCb, organizer: Organizer):
    category_id = callback_data.category_id or None

    def build():
        students = list(svc.admin_students(organizer, category_id))
        label = students[0].age_category.name if category_id and students else "barchasi"
        return len(students), label, excel.export_students(students) if students else None

    try:
        count, label, data = await db(build)()
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    if not count:
        await callback.answer("Bu toifada o'quvchilar yo'q.", show_alert=True)
        return
    await callback.answer("⏳ Tayyorlanmoqda...")
    slug = label.replace(" ", "_").replace("+", "plus")
    await callback.message.answer_document(
        BufferedInputFile(data, filename=f"oquvchilar_{slug}_{timezone.localdate():%Y%m%d}.xlsx"),
        caption=f"👨‍🎓 O'quvchilar ({label}): <b>{count}</b> ta",
    )


@router.callback_query(ExportCb.filter(F.kind == "teachers"))
async def export_teachers(callback: CallbackQuery, organizer: Organizer):
    def build():
        teachers = list(svc.admin_teachers(organizer))
        return len(teachers), excel.export_teachers(teachers) if teachers else None

    count, data = await db(build)()
    if not count:
        await callback.answer("Hali o'qituvchilar yo'q.", show_alert=True)
        return
    await callback.answer("⏳ Tayyorlanmoqda...")
    await callback.message.answer_document(
        BufferedInputFile(data, filename=f"oqituvchilar_{timezone.localdate():%Y%m%d}.xlsx"),
        caption=f"👨‍🏫 O'qituvchilar: <b>{count}</b> ta",
    )
