from aiogram.fsm.state import State, StatesGroup


class TeacherRegistration(StatesGroup):
    full_name = State()
    phone = State()
    region = State()
    center_name = State()
    confirm = State()


class AddStudent(StatesGroup):
    full_name = State()
    age = State()


class ImportStudents(StatesGroup):
    waiting_file = State()


class EditStudent(StatesGroup):
    full_name = State()
    age = State()


class ParentLookup(StatesGroup):
    code = State()


class AddChannel(StatesGroup):
    telegram = State()
    instagram = State()


class BroadcastFlow(StatesGroup):
    message = State()
    confirm = State()
