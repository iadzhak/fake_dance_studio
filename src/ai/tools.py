from datetime import date, time, datetime

from langchain.tools import tool
from langchain_core.messages import ToolMessage, AIMessage
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command, Overwrite
from pydantic import BaseModel, Field

from src.repositories import TeacherRepo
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
async def book_lesson(teacher_id: int, on_datetime: datetime, lessons: int, runtime: ToolRuntime):
    """Записать на урок."""
    async with container() as c:
        booking = await c.get(BookingService)
        if not await booking.check_availability(teacher_id, on_datetime, lessons):
            raise ValueError('Время занято')
        teachers = await c.get(TeacherRepo)
        teacher_mapping = await teachers.get_id_mapper()
    result = f'{teacher_mapping[teacher_id]} {on_datetime:%d.%m %H:%M}'
    return Command(
        update={
            'messages': [
                ToolMessage(
                    content='Success',
                    tool_call_id=runtime.tool_call_id
                )
            ],
            'booked_lessons': [result]
        }
    )


@tool(return_direct=True)
async def call_admin(reason: str, runtime: ToolRuntime):
    """Передать запрос администратору."""
    return Command(
        update={
            'handoff': set_handoff(),
            'messages': [ToolMessage(content=reason, tool_call_id=runtime.tool_call_id)]
        }
    )


@tool(return_direct=True)
async def finish_booking(runtime: ToolRuntime):
    """Завершение записи на урок/уроки."""
    lessons: list[str] | None = runtime.state.get('booked_lessons')
    if not lessons:
        return Command(
            update={
                'topic': None,
                'messages': [
                    ToolMessage(
                        content='Запись на урок не оформлена.',
                        name='finish_booking',
                        tool_call_id=runtime.tool_call_id
                    )
                ]
            }
        )
    total = ['Вы записаны на:', *lessons]
    result = '\n-'.join(total)
    return Command(
        update={
            'topic': None,
            'messages': [
                ToolMessage(
                    content=result,
                    name='finish_booking',
                    tool_call_id=runtime.tool_call_id
                ),
            ],
            'booked_lessons': Overwrite([])
        }
    )
