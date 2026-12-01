from dataclasses import dataclass
from typing import Annotated, NotRequired, Literal

from langchain.agents import AgentState

Topics = Literal['booking']


def merge_booked_lessons(current: list[str] | None, added: list[str]) -> list[str]:
    # Старые checkpoints могут содержать None после завершения записи.
    return (current or []) + added


class State(AgentState):
    """Состояние агента.
    - handoff: ставится дата время до какого момента не отвечать.
    """
    handoff: NotRequired[str]
    topic: NotRequired[Topics]
    booked_lessons: NotRequired[Annotated[list[str], merge_booked_lessons]]


@dataclass
class Context:
    """Контекст агента. Дополнительная информация."""
    full_name: str
