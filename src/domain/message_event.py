from dataclasses import dataclass
from enum import StrEnum


class EventStatus(StrEnum):
    PENDING = 'pending'
    SUCCESS = 'success'
    FAILED = 'failed'


@dataclass(frozen=True)
class MessageEvent:
    client_id: int
    text: str | None
    outgoing: bool

    def as_dict(self) -> dict:
        return {
            'client_id': self.client_id,
            'text': self.text,
            'outgoing': self.outgoing
        }
