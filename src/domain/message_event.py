from dataclasses import dataclass
from enum import StrEnum


class EventStatus(StrEnum):
    PENDING = 'pending'
    SUCCESS = 'success'
    FAILED = 'failed'


@dataclass(frozen=True)
class MessageIncoming:
    client_id: int
    text: str | None
    outgoing: bool

    def as_dict(self) -> dict:
        return {
            'client_id': self.client_id,
            'text': self.text,
            'outgoing': self.outgoing
        }


@dataclass(frozen=True)
class MessageOutgoing:
    chat_id: int
    text: str

    def as_dict(self) -> dict:
        return {
            'chat_id': self.chat_id,
            'text': self.text
        }
