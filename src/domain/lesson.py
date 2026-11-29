from dataclasses import dataclass
from datetime import datetime, timedelta


def _parse_color_id(value: str | int | None) -> int | None:
    """Google отдаёт colorId строкой ('1'..'11'); у события с цветом календаря по умолчанию поля нет."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _pretty_duration(t: timedelta) -> str:
    days = t.days
    hours = t.seconds // 3600
    minutes = t.seconds // 60 % 60
    result = []
    if days > 0:
        result.append(f'{days}д.')
    if hours > 0:
        result.append(f'{hours}ч.')
    if minutes > 0:
        result.append(f'{minutes}м.')
    return ' '.join(result)


@dataclass
class Lesson:
    colorId: int | None
    start: datetime
    end: datetime
    summary: str
    description: str

    @classmethod
    def from_google_dict(cls, data: dict) -> 'Lesson':
        parse_dt = lambda x: data[x].get('dateTime') or data[x].get('date')
        get_dt = lambda x: datetime.fromisoformat(parse_dt(x))
        return cls(
            colorId=_parse_color_id(data.get('colorId')),
            start=get_dt('start'),
            end=get_dt('end'),
            summary=data.get('summary', ''),
            description=data.get('description', ''),
        )

    @property
    def full_description(self) -> str:
        return f'{self.summary}\n{self.description}'

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    @property
    def duration_pretty(self) -> str:
        return _pretty_duration(self.duration)
