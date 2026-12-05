from datetime import date, time

from langchain.agents import create_agent
from pydantic import BaseModel, Field

from src.ai.models import get_model
from src.ai_2.prompts import build_prompt


class Lesson(BaseModel):
    teacher_id: int = Field(description='Teacher ID from the list. Use 0 if unspecified, ambiguous or not listed.')
    on_date: date | None = Field(None, description='YYYY-MM-DD ISO format.')
    on_time: time | None = Field(None, description='HH:MM:SS ISO format.')
    amount: int | None = Field(None, description='Amount of lesson.')
    confirmed: bool = Field(False, description='Lesson confirmed.')


class CurrentBooking(BaseModel):
    lessons: list[Lesson] | None
    unclear: bool = Field(False, description='Unclear.')


agent = create_agent(
    model=get_model(temperature=0),
    middleware=[build_prompt],
    response_format=CurrentBooking
)
