from dataclasses import dataclass


@dataclass
class Client:
    id: int
    name: str
    surname: str
    phone: str
    tg_username: str
    ai_response: bool
