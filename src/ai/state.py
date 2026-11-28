from dataclasses import dataclass
from typing import NotRequired

from langchain.agents import AgentState


class State(AgentState):
    """Состояние агента.
    - handoff: ставится дата время до какого момента не отвечать.
    """
    handoff: NotRequired[str]


@dataclass
class Context:
    """Контекст агента. Дополнительная информация."""
    full_name: str
