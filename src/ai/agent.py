from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from src.ai.state import State
from src.ai.models import get_model
from src.ai.tools import call_admin, get_available_slots, book_lesson
from src.ai.prompts import build_prompt
from src.ai.middlewares import guard

agent = create_agent(
    model=get_model(),
    state_schema=State,
    tools=[call_admin, get_available_slots, book_lesson],
    middleware=[guard, build_prompt],  # add summarization middleware
    # checkpointer=InMemorySaver()  # TODO: implement AsyncPostgres checkpointer
)
