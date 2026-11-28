from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.core.settings import settings


def now() -> datetime:
    return datetime.now(tz=ZoneInfo(settings.tz_name))


def set_handoff() -> str:
    until = now() + timedelta(minutes=settings.handoff_minutes)
    return until.isoformat()


def can_answer(until_iso: str | None) -> bool:
    if not until_iso:
        return True
    until = datetime.fromisoformat(until_iso)
    return now() > until
