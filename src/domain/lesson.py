import re
from dataclasses import dataclass
from datetime import time, timedelta

from src.domain.event import Event

RENTAL_MARKER = 'аренд'
BUSY_PATTERN = re.compile(r'\b(нет|занят\w*)\b', re.IGNORECASE)


def pretty_duration(d: timedelta) -> str:
    total_minutes = int(d.total_seconds() // 60)
    hours_total, minutes = divmod(total_minutes, 60)
    days, hours = divmod(hours_total, 24)

    parts = []
    if days:
        parts.append(f'{days} д.')
    if days or hours:
        parts.append(f'{hours} ч.')
    if minutes or not parts:
        parts.append(f'{minutes} мин.')
    return ' '.join(parts)


@dataclass(frozen=True)
class Lesson:
    start: time
    duration: timedelta
    title: str

    @classmethod
    def from_event(cls, event: Event) -> 'Lesson':
        return cls(event.start.time(), event.end - event.start, event.summary)

    @property
    def is_rental(self) -> bool:
        return RENTAL_MARKER in self.title.lower()

    @property
    def is_busy(self) -> bool:
        return bool(BUSY_PATTERN.search(self.title))

    @property
    def description(self) -> str:
        return f' ({pretty_duration(self.duration)}) {self.title}'
