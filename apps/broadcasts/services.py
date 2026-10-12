from django.utils import timezone

from apps.accounts.models import TelegramUser, Teacher
from apps.broadcasts.models import Broadcast
from apps.competitions.models import ParentLink
from apps.competitions.services.errors import ServiceError
from apps.competitions.services.students import get_active_competition
from apps.core.models import Organizer


def recipient_ids(organizer: Organizer, audience: str, age_category_id: int | None = None) -> list[int]:
    """Qabul qiluvchilarning Telegram ID'lari (takrorlanmas, bloklanganlarsiz)."""
    reachable = {"is_blocked": False, "bot_blocked": False}
    if audience == Broadcast.Audience.ALL:
        qs = TelegramUser.objects.filter(organizer=organizer, **reachable).values_list("telegram_id", flat=True)
    elif audience == Broadcast.Audience.TEACHERS:
        qs = Teacher.objects.filter(
            organizer=organizer, status=Teacher.Status.APPROVED,
            **{f"user__{k}": v for k, v in reachable.items()},
        ).values_list("user__telegram_id", flat=True)
    elif audience == Broadcast.Audience.PARENTS:
        try:
            competition = get_active_competition(organizer)
        except ServiceError:
            return []
        links = ParentLink.objects.filter(
            student__organizer=organizer, student__competition=competition,
            **{f"parent__{k}": v for k, v in reachable.items()},
        )
        if age_category_id:
            links = links.filter(student__age_category_id=age_category_id)
        qs = links.values_list("parent__telegram_id", flat=True)
    else:
        raise ServiceError("Noma'lum auditoriya.")
    return sorted(set(qs))


def running_broadcast(organizer: Organizer) -> Broadcast | None:
    return Broadcast.objects.filter(organizer=organizer, status=Broadcast.Status.RUNNING).first()


def start_broadcast(
    admin: TelegramUser, *, audience: str, age_category_id: int | None,
    source_chat_id: int, source_message_id: int, preview: str, total: int,
) -> Broadcast:
    if running_broadcast(admin.organizer):
        raise ServiceError("Boshqa xabar hali yuborilmoqda. U tugashini kuting.")
    return Broadcast.objects.create(
        organizer=admin.organizer, created_by=admin, audience=audience, age_category_id=age_category_id,
        source_chat_id=source_chat_id, source_message_id=source_message_id, preview=preview[:200], total=total,
    )


def save_progress(broadcast_id: int, sent: int, failed: int, blocked: int) -> None:
    Broadcast.objects.filter(id=broadcast_id).update(sent=sent, failed=failed, blocked=blocked)


def finish_broadcast(broadcast_id: int, status: str) -> Broadcast:
    Broadcast.objects.filter(id=broadcast_id).update(status=status, finished_at=timezone.now())
    return Broadcast.objects.select_related("age_category").get(id=broadcast_id)


def cancel_requested(broadcast_id: int) -> bool:
    return Broadcast.objects.filter(id=broadcast_id, status=Broadcast.Status.CANCELLED).exists()


def request_cancel(organizer: Organizer, broadcast_id: int) -> bool:
    return bool(
        Broadcast.objects.filter(id=broadcast_id, organizer=organizer, status=Broadcast.Status.RUNNING)
        .update(status=Broadcast.Status.CANCELLED)
    )


def mark_bot_blocked(organizer: Organizer, telegram_id: int) -> None:
    TelegramUser.objects.filter(organizer=organizer, telegram_id=telegram_id).update(bot_blocked=True)


def mark_interrupted() -> int:
    """Bot qayta ishga tushganda yarim qolgan yuborishlarni belgilaydi."""
    return Broadcast.objects.filter(status=Broadcast.Status.RUNNING).update(
        status=Broadcast.Status.INTERRUPTED, finished_at=timezone.now(),
    )


