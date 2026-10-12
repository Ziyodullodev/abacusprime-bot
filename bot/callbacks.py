from aiogram.filters.callback_data import CallbackData


class RegionCb(CallbackData, prefix="reg"):
    region_id: int


class ConfirmCb(CallbackData, prefix="cfm"):
    action: str  # "yes" | "no"


class TeacherReviewCb(CallbackData, prefix="trv"):
    teacher_id: int
    approve: bool


class StudentsPageCb(CallbackData, prefix="stp"):
    page: int


class StudentCb(CallbackData, prefix="std"):
    action: str  # view | edit_name | edit_age | delete | delete_yes
    student_id: int
    page: int = 0


class ChildCb(CallbackData, prefix="chd"):
    action: str  # view | unlink
    student_id: int


class RoleCb(CallbackData, prefix="role"):
    role: str  # "teacher" | "parent"


class SubCheckCb(CallbackData, prefix="sub"):
    pass


class ChannelCb(CallbackData, prefix="chn"):
    action: str  # delete | add_tg | add_ig | list
    channel_id: int = 0


class ExportCb(CallbackData, prefix="exp"):
    kind: str  # students | teachers | menu
    category_id: int = 0  # 0 — barchasi


class BroadcastCb(CallbackData, prefix="bc"):
    audience: str  # all | teachers | parents | parents_menu | menu
    category_id: int = 0


class BroadcastActionCb(CallbackData, prefix="bca"):
    action: str  # send | cancel | stop
    broadcast_id: int = 0
