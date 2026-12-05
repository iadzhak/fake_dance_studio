from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from src.ai.state import State
from src.ai.models import get_model
from src.ai.tools import call_admin, get_available_slots, book_lesson, finish_booking
from src.ai.prompts import build_prompt
from src.ai.middlewares import guard, choose_topic, publish_booking_result

agent = create_agent(
    model=get_model(temperature=0),
    state_schema=State,
    tools=[call_admin, get_available_slots, book_lesson, finish_booking],
    middleware=[guard, choose_topic, build_prompt, publish_booking_result],  # add summarization middleware
    # checkpointer=InMemorySaver()
)
