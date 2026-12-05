from dataclasses import dataclass


@dataclass
class Client:
    id: int
    name: str
    surname: str
    phone: str
    tg_id: int
    ai_response: bool
