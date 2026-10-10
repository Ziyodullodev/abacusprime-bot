from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services import excel
from apps.competitions.services import students as svc
from apps.competitions.services.errors import ServiceError
from bot import keyboards, texts
from bot.callbacks import StudentCb, StudentsPageCb
from bot.filters import FREE_TEXT, ApprovedTeacher
from bot.keyboards import STUDENTS_PER_PAGE
from bot.states import AddStudent, EditStudent, ImportStudents
from bot.texts import h
from bot.utils import db, safe_edit, send_main_menu

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_ERRORS_SHOWN = 30

router = Router(name="teacher")
router.message.filter(ApprovedTeacher())
router.callback_query.filter(ApprovedTeacher())


def _registration_editable(teacher: Teacher) -> bool:
    try:
        stage = svc.get_registration_stage(svc.get_active_competition(teacher.organizer))
    except ServiceError:
        return False
    return stage.is_list_editable()


# ---------- Bittalab qo'shish ----------

@router.message(F.text == texts.BTN_ADD_STUDENT)
async def add_start(message: Message, state: FSMContext, teacher: Teacher):
    await state.clear()
    if not await db(_registration_editable)(teacher):
        await message.answer("Ro'yxatga olish hozir yopiq (muddat tugagan yoki musobaqa sozlanmagan).")
        return
    await state.set_state(AddStudent.full_name)
    await message.answer(texts.ADD_ASK_NAME, reply_markup=keyboards.cancel_menu())


@router.message(AddStudent.full_name, FREE_TEXT)
async def add_name(message: Message, state: FSMContext):
    try:
        name = svc.clean_full_name(message.text)
    except ServiceError as exc:
        await message.answer(exc.message)
        return
    await state.update_data(full_name=name)
    await state.set_state(AddStudent.age)
    await message.answer(texts.ADD_ASK_AGE.format(name=h(name)))


@router.message(AddStudent.age, FREE_TEXT)
async def add_age(message: Message, state: FSMContext, teacher: Teacher):
    data = await state.get_data()
    try:
        age = await db(svc.validate_age)(teacher.organizer, message.text)
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")  # yosh xato — yoshni qayta so'raymiz
        return
    try:
        student = await db(svc.create_student)(teacher, data["full_name"], age)
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        await state.set_state(AddStudent.full_name)
        await message.answer(texts.ADD_ASK_NAME)
        return
    await message.answer("✅ Qo'shildi!\n\n" + texts.student_card(student, for_teacher=True))
    await state.set_state(AddStudent.full_name)
    await message.answer(texts.ADD_NEXT)


# ---------- Excel import ----------

@router.message(F.text == texts.BTN_IMPORT_EXCEL)
async def import_start(message: Message, state: FSMContext, teacher: Teacher):
    await state.clear()
    if not await db(_registration_editable)(teacher):
        await message.answer("Ro'yxatga olish hozir yopiq (muddat tugagan yoki musobaqa sozlanmagan).")
        return
    template = await db(excel.build_import_template)()
    await message.answer_document(
        BufferedInputFile(template, filename="oquvchilar_shablon.xlsx"),
        caption=texts.IMPORT_INSTRUCTIONS,
        reply_markup=keyboards.cancel_menu(),
    )
    await state.set_state(ImportStudents.waiting_file)


@router.message(ImportStudents.waiting_file, F.document)
async def import_file(message: Message, state: FSMContext, bot: Bot, user: TelegramUser, teacher: Teacher):
    document = message.document
    if not (document.file_name or "").lower().endswith(".xlsx"):
        await message.answer(texts.IMPORT_WRONG_FILE)
        return
    if document.file_size and document.file_size > MAX_FILE_SIZE:
        await message.answer(texts.IMPORT_TOO_BIG)
        return

    await message.answer(texts.IMPORT_PROCESSING)
    buffer = await bot.download(document)
    try:
        report = await db(excel.import_students)(teacher, buffer.read())
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        return

    lines = [f"✅ Qo'shildi: <b>{len(report.created)}</b>"]
    if report.errors:
        lines.append(f"❌ Xato: <b>{len(report.errors)}</b>\n")
        lines += [f"{row}-qator: {h(msg)}" for row, msg in report.errors[:MAX_ERRORS_SHOWN]]
        if len(report.errors) > MAX_ERRORS_SHOWN:
            lines.append(f"... va yana {len(report.errors) - MAX_ERRORS_SHOWN} ta")
        lines.append("\nXatolarni tuzatib, faqat o'sha qatorlarni qayta yuborishingiz mumkin.")
    await message.answer("\n".join(lines))

    if report.created:
        file_bytes = await db(excel.export_students)(report.created)
        await message.answer_document(
            BufferedInputFile(file_bytes, filename="yangi_oquvchilar_kodlar.xlsx"),
            caption="Yangi qo'shilgan o'quvchilar va ularning kodlari.",
        )
    await state.clear()
    await send_main_menu(message, user, teacher)


@router.message(ImportStudents.waiting_file, ~F.text.in_(texts.MENU_BUTTONS))
async def import_hint(message: Message):
    await message.answer(texts.IMPORT_WRONG_FILE)


# ---------- Ro'yxat va o'quvchi kartasi ----------

def _page(teacher: Teacher, page: int):
    qs = svc.teacher_students(teacher)
    total = qs.count()
    pages = max(1, -(-total // STUDENTS_PER_PAGE))
    page = min(max(page, 0), pages - 1)
    items = list(qs[page * STUDENTS_PER_PAGE:(page + 1) * STUDENTS_PER_PAGE])
    return items, page, total


def _list_text(total: int) -> str:
    return f"📋 <b>O'quvchilaringiz: {total} ta</b>\n⚠️ — yosh istisnosi\n\nTahrirlash uchun o'quvchini tanlang:"


@router.message(F.text == texts.BTN_MY_STUDENTS)
async def list_students(message: Message, state: FSMContext, teacher: Teacher):
    await state.clear()
    items, page, total = await db(_page)(teacher, 0)
    if total == 0:
        await message.answer(texts.EMPTY_LIST)
        return
    await message.answer(_list_text(total), reply_markup=keyboards.students_page(items, page, total))


@router.callback_query(StudentsPageCb.filter())
async def list_page(callback: CallbackQuery, callback_data: StudentsPageCb, state: FSMContext, teacher: Teacher):
    await state.clear()
    items, page, total = await db(_page)(teacher, callback_data.page)
    if total == 0:
        await safe_edit(callback.message, texts.EMPTY_LIST)
    else:
        await safe_edit(callback.message, _list_text(total), keyboards.students_page(items, page, total))
    await callback.answer()


async def _show_card(callback: CallbackQuery, teacher: Teacher, student_id: int, page: int, prefix: str = ""):
    def load():
        return svc.get_teacher_student(teacher, student_id), _registration_editable(teacher)

    student, editable = await db(load)()
    text = prefix + texts.student_card(student, for_teacher=True)
    if not editable:
        text += "\n\n🔒 Ro'yxat qulflangan — o'zgartirib bo'lmaydi."
    await safe_edit(callback.message, text, keyboards.student_actions(student.id, page, editable))


@router.callback_query(StudentCb.filter(F.action == "view"))
async def student_view(callback: CallbackQuery, callback_data: StudentCb, state: FSMContext, teacher: Teacher):
    await state.clear()
    try:
        await _show_card(callback, teacher, callback_data.student_id, callback_data.page)
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    await callback.answer()


@router.callback_query(StudentCb.filter(F.action.in_({"edit_name", "edit_age"})))
async def student_edit_start(callback: CallbackQuery, callback_data: StudentCb, state: FSMContext):
    await state.set_state(EditStudent.full_name if callback_data.action == "edit_name" else EditStudent.age)
    await state.update_data(student_id=callback_data.student_id, page=callback_data.page)
    prompt = texts.ASK_NEW_NAME if callback_data.action == "edit_name" else texts.ASK_NEW_AGE
    await callback.message.answer(prompt, reply_markup=keyboards.cancel_menu())
    await callback.answer()


@router.message(EditStudent.full_name, FREE_TEXT)
@router.message(EditStudent.age, FREE_TEXT)
async def student_edit_save(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher):
    data = await state.get_data()
    is_name = await state.get_state() == EditStudent.full_name.state
    kwargs = {"full_name": message.text} if is_name else {"age": message.text}
    try:
        student = await db(svc.update_student)(teacher, data["student_id"], **kwargs)
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        return
    await state.clear()
    await message.answer("✅ Saqlandi.\n\n" + texts.student_card(student, for_teacher=True))
    await send_main_menu(message, user, teacher)


@router.callback_query(StudentCb.filter(F.action == "delete"))
async def student_delete_ask(callback: CallbackQuery, callback_data: StudentCb, teacher: Teacher):
    try:
        student = await db(svc.get_teacher_student)(teacher, callback_data.student_id)
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    await callback.message.edit_text(
        texts.CONFIRM_DELETE.format(name=h(student.full_name)),
        reply_markup=keyboards.delete_confirm(student.id, callback_data.page),
    )
    await callback.answer()


@router.callback_query(StudentCb.filter(F.action == "delete_yes"))
async def student_delete(callback: CallbackQuery, callback_data: StudentCb, teacher: Teacher):
    try:
        await db(svc.delete_student)(teacher, callback_data.student_id)
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    await callback.answer(texts.DELETED)
    items, page, total = await db(_page)(teacher, callback_data.page)
    if total == 0:
        await callback.message.edit_text(texts.EMPTY_LIST)
    else:
        await callback.message.edit_text(_list_text(total), reply_markup=keyboards.students_page(items, page, total))


# ---------- Eksport va statistika ----------

@router.message(F.text == texts.BTN_EXPORT)
async def export(message: Message, state: FSMContext, teacher: Teacher):
    await state.clear()

    def build():
        students = list(svc.teacher_students(teacher))
        return len(students), excel.export_students(students) if students else None

    count, file_bytes = await db(build)()
    if not count:
        await message.answer(texts.EMPTY_LIST)
        return
    await message.answer_document(
        BufferedInputFile(file_bytes, filename="oquvchilarim.xlsx"),
        caption=f"📤 {count} ta o'quvchi. Kodlarni ota-onalarga tarqating.",
    )


@router.message(F.text == texts.BTN_STATS)
async def stats(message: Message, state: FSMContext, teacher: Teacher):
    await state.clear()
    data = await db(svc.teacher_stats)(teacher)
    lines = ["📊 <b>Statistika</b>\n", f"Jami o'quvchilar: <b>{data.total}</b>"]
    lines += [f"• {h(name)}: {count}" for name, count in data.by_category]
    if data.exceptions:
        lines.append(f"\n⚠️ Yosh istisnosi: {data.exceptions}")
    await message.answer("\n".join(lines))
