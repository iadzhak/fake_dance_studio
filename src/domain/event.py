from dataclasses import dataclass
from datetime import datetime


def _parse_color_id(value: str | int | None) -> int | None:
    """Google отдаёт colorId строкой ('1'..'11'); у события с цветом календаря по умолчанию поля нет."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@dataclass
class Event:
    colorId: int | None
    start: datetime
    end: datetime
    htmlLink: str
    summary: str
    description: str

    @classmethod
    def from_dict(cls, data: dict) -> 'Event':
        parse_dt = lambda x: data[x].get('dateTime') or data[x].get('date')
        get_dt = lambda x: datetime.fromisoformat(parse_dt(x))
        return cls(
            colorId=_parse_color_id(data.get('colorId')),
            start=get_dt('start'),
            end=get_dt('end'),
            htmlLink=data.get('htmlLink', ''),
            summary=data.get('summary', ''),
            description=data.get('description', ''),
        )
