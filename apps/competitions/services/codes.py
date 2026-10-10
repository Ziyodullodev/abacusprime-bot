import re
import secrets

# Chalkashtiradigan belgilar yo'q: 0/O, 1/I/L.
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
CODE_LENGTH = 5  # 31^5 ≈ 28,6 mln kombinatsiya

_CODE_RE = re.compile(rf"^(?:(?P<prefix>[A-Z]{{1,5}})[-\s]?)?(?P<body>[{ALPHABET}]{{{CODE_LENGTH}}})$")


def generate_code(prefix: str) -> str:
    body = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    return f"{prefix.upper()}-{body}"


def normalize_code(raw: str, prefix: str) -> str | None:
    """Foydalanuvchi kiritgan kodni kanonik shaklga keltiradi.
    'ap-7k3m9', 'AP 7K3M9', '7k3m9' → 'AP-7K3M9'. Mos kelmasa None."""
    text = (raw or "").strip().upper()
    match = _CODE_RE.match(text)
    if not match:
        return None
    if match.group("prefix") and match.group("prefix") != prefix.upper():
        return None
    return f"{prefix.upper()}-{match.group('body')}"
