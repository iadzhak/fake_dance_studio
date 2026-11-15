from dataclasses import dataclass
from datetime import datetime


@dataclass
class Event:
    colorId: str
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
            colorId=data.get('colorId', ''),
            start=get_dt('start'),
            end=get_dt('end'),
            htmlLink=data.get('htmlLink', ''),
            summary=data.get('summary', ''),
            description=data.get('description', ''),
        )
