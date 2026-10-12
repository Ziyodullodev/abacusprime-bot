import re

from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer, RequiredChannel

_INSTAGRAM_RE = re.compile(r"^(?:https?://)?(?:www\.)?instagram\.com/([A-Za-z0-9_.]{1,30})/?(?:\?.*)?$")
_INSTAGRAM_NAME_RE = re.compile(r"^@?([A-Za-z0-9_.]{1,30})$")


def list_channels(organizer: Organizer) -> list[RequiredChannel]:
    return list(RequiredChannel.objects.filter(organizer=organizer, is_active=True))


def telegram_channels(organizer: Organizer) -> list[RequiredChannel]:
    return [c for c in list_channels(organizer) if c.kind == RequiredChannel.Kind.TELEGRAM]


def add_telegram_channel(organizer: Organizer, chat_id: int, title: str, url: str) -> RequiredChannel:
    channel, created = RequiredChannel.objects.get_or_create(
        organizer=organizer, chat_id=chat_id,
        defaults={"kind": RequiredChannel.Kind.TELEGRAM, "title": title[:200], "url": url},
    )
    if not created:
        if channel.is_active:
            raise ServiceError("Bu kanal ro'yxatda allaqachon bor.")
        channel.title, channel.url, channel.is_active = title[:200], url, True
        channel.save(update_fields=["title", "url", "is_active"])
    return channel


def parse_instagram(raw: str) -> tuple[str, str]:
    """Havola yoki @username → (nomi, to'liq havola)."""
    text = (raw or "").strip()
    match = _INSTAGRAM_RE.match(text) or _INSTAGRAM_NAME_RE.match(text)
    if not match:
        raise ServiceError("Instagram havolasi noto'g'ri. Masalan: https://instagram.com/abacusprime yoki @abacusprime")
    name = match.group(1)
    return f"@{name}", f"https://instagram.com/{name}"


def add_instagram(organizer: Organizer, raw: str) -> RequiredChannel:
    title, url = parse_instagram(raw)
    if RequiredChannel.objects.filter(organizer=organizer, url=url, is_active=True).exists():
        raise ServiceError("Bu Instagram sahifa ro'yxatda allaqachon bor.")
    return RequiredChannel.objects.create(
        organizer=organizer, kind=RequiredChannel.Kind.INSTAGRAM, title=title, url=url,
    )


def delete_channel(organizer: Organizer, channel_id: int) -> None:
    RequiredChannel.objects.filter(organizer=organizer, id=channel_id).delete()
