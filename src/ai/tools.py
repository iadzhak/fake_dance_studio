from datetime import date, time, datetime

from langchain.tools import tool
from langchain_core.messages import ToolMessage
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command
from pydantic import BaseModel, Field

from src.ai.clock import set_handoff
from src.services.booking_service import BookingService
from src.dependencies import container


class GetAvailableSlotsInput(BaseModel):
    """Схема данных для получения свободных слотов."""
    teacher_id: int
    on_date: date = Field(description='YYYY-MM-DD format (ISO-8601).')
    lessons: int = Field(1, description='Lessons in a row')


@tool(args_schema=GetAvailableSlotsInput)
async def get_available_slots(teacher_id: int, on_date: date, lessons: int = 1):
    """Получить свободные окна преподавателя на день."""
    async with container() as c:
        booking = await c.get(BookingService)
        return await booking.get_available_slots(teacher_id, on_date, lessons)


class BookLessonInput(BaseModel):
    """Схема для записи урока."""
    teacher_id: int
    on_datetime: datetime = Field(description='YYYY-MM-DD HH:MM:SS format (ISO-8601).')
    lessons: int = Field(description='How many lessons in a row')


@tool(args_schema=BookLessonInput)
async def book_lesson(teacher_id: int, on_datetime: datetime, lessons: int):
    """Записать на урок."""
    async with container() as c:
        booking = await c.get(BookingService)
        if not await booking.check_availability(teacher_id, on_datetime, lessons):
            raise ValueError('Время занято')
    return True


@tool(return_direct=True)
async def call_admin(reason: str, runtime: ToolRuntime):
    """Передать запрос администратору."""
    return Command(
        update={
            'handoff': set_handoff(),
            'messages': [ToolMessage(content=reason, tool_call_id=runtime.tool_call_id)]
        }
    )
