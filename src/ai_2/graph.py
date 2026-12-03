from typing import Literal, NotRequired

from dotenv import load_dotenv

load_dotenv()

from datetime import date, time

from langchain.agents import create_agent
from langgraph.graph import MessagesState, START, END, StateGraph
from langchain.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel, Field
from dishka import FromDishka
from petrovich import Petrovich, Case, Gender

from src.services.booking_service import BookingService
from src.uow import UnitOfWork
from src.ai.models import get_model
from src.ai_2.deps import inject
from src.ai_2.prompts import build_prompt_changes
from src.core.settings import Settings

p = Petrovich()


class LessonChanges(BaseModel):
    teacher_id: int | None = Field(None, description='Teacher ID')
    on_date: date | None = Field(None, description='YYYY-MM-DD ISO format.')
    on_time: time | None = Field(None, description='HH:MM:SS ISO format.')
    amount: int | None = Field(None, description='Amount of lesson.')
    handoff: bool = Field(False, description='Позвать администратора.')

    def info(self) -> str:
        return self.model_dump_json(exclude_none=True)


class Lesson(LessonChanges):
    shift_time: bool = False


class ParsedReply(BaseModel):
    intent: Literal[
        'check_availability', 'request_booking', 'keep_original_time',
        'reject_options', 'handoff',
    ]
    teacher_id: int | None = None
    on_date: date | None = None
    on_time: time | None = None
    clear_time: bool = False


agent = create_agent(
    get_model(),
    response_format=ParsedReply
)


class State(MessagesState):
    lesson: Lesson
    step: Literal['check_time', 'book_lesson', 'parse_changes']
    shift: NotRequired[bool]
    wants_booking: NotRequired[bool]
    last_question: NotRequired[str | None]


async def start(state: State):
    if not state.get('step'):
        return {'step': 'check_time'}
    return {}


@inject
async def parse_changes(state: State, uow: FromDishka[UnitOfWork], settings: FromDishka[Settings]):
    lesson = state.get('lesson')
    async with uow:
        teacher_mappings = await uow.teachers.get_id_mapper(for_booking=True)
        teacher_mappings[0] = 'Другой'
    prompt = await build_prompt_changes(
        current=lesson.info(),
        teacher_mappings=teacher_mappings,
        lesson_duration=settings.lesson_minutes,
        book_ahead=settings.book_ahead_days,
        last_question=state.get('last_question'),
    )
    response = await agent.ainvoke({
        'messages': [SystemMessage(prompt), state['messages'][-1]],
    })
    parsed: ParsedReply = response['structured_response']
    if parsed.intent == 'reject_options':
        return Command(goto=END, update=ask('Какое другое время или день вам подойдёт?'))

    updates = {
        key: value
        for key, value in parsed.model_dump(
            include={'teacher_id', 'on_date', 'on_time'}, exclude_none=True,
        ).items()
        if value != getattr(lesson, key)
    }
    if parsed.clear_time:
        updates['on_time'] = None
    shift = bool(state.get('shift')) and not {'teacher_id', 'on_date'}.intersection(updates)
    keep_original = parsed.intent == 'keep_original_time'
    if (
        parsed.intent == 'handoff'
        or (parsed.teacher_id is not None and parsed.teacher_id not in teacher_mappings)
        or parsed.teacher_id == 0
        or (keep_original and (not shift or updates or lesson.on_time is None))
    ):
        return Command(
            goto=END,
            update={
                'wants_booking': False,
                'messages': [AIMessage('Запрос передан администратору.')],
            },
        )
    return Command(goto='check_time', update={
        'lesson': lesson.model_copy(update=updates),
        'shift': shift,
        'wants_booking': keep_original or (
            parsed.intent == 'request_booking'
            and parsed.on_time is not None
            and not parsed.clear_time
        ),
    })


def ask(question: str, prefix: str = ''):
    return {
        'messages': [AIMessage(f'{prefix} {question}'.strip())],
        'step': 'parse_changes',
        'last_question': question,
        'wants_booking': False,
    }


@inject
async def check_time(state: State, booking: FromDishka[BookingService]):
    lesson = state.get('lesson')

    best, other = await booking.get_available_time(lesson.teacher_id, lesson.on_date, 1)
    requested = lesson.on_time
    wants_booking = state.get('wants_booking', False)
    available = requested in best or requested in other
    if available and not wants_booking:
        return ask('Какое время вам подходит?', f'В {requested:%H:%M} свободно.')
    if wants_booking and available and (requested in best or state.get('shift') or not best):
        return Command(goto='book_lesson')
    if not best:
        return ask('Какой другой день вам подойдёт?', 'Подходящих окон на этот день нет.')
    if requested is None:
        suggestion = ', '.join(f'{slot:%H:%M}' for slot in sorted(best))
        return ask('Какое время вам подходит?', f'На {lesson.on_date:%d.%m} есть окна в {suggestion}.')

    earlier = max((slot for slot in best if slot < requested), default=None)
    later = min((slot for slot in best if slot > requested), default=None)
    suggestion = ' или '.join(f'{slot:%H:%M}' for slot in (earlier, later) if slot is not None)
    if available:
        return {
            **ask(
                'Можете сдвинуться с исходного времени?',
                f'В {requested:%H:%M} можно. Из ближайших вариантов есть {suggestion}.',
            ),
            'shift': True,
        }
    return ask(
        'Какое время вам подходит?',
        f'Это время занято. Ближайшее могу предложить в {suggestion}.',
    )


@inject
async def book_lesson(state: State, uow: FromDishka[UnitOfWork]):
    lesson = state.get('lesson')
    async with uow:
        teacher = await uow.teachers.get_by_id(lesson.teacher_id)
    teacher_name = p.firstname(teacher.name, Case.DATIVE, Gender.MALE)
    on_date = lesson.on_date.strftime('%d.%m')
    on_time = lesson.on_time.strftime('%H:%M')
    confirmation = f'Записали вас к {teacher_name} на {on_date} в {on_time}'
    return {
        'messages': [AIMessage(confirmation)],
        'step': 'check_time',
        'shift': False,
        'last_question': None,
        'wants_booking': False,
    }


def route(state: State):
    return state.get('step')


builder = StateGraph(State)
builder.add_node(check_time)
builder.add_node(book_lesson)
builder.add_node(start)
builder.add_node(parse_changes)

builder.add_edge(START, 'start')
builder.add_conditional_edges('start', route)

graph = builder.compile(
    checkpointer=InMemorySaver()
)

if __name__ == '__main__':
    import asyncio
    from pprint import pprint

    booking = LessonChanges(
        teacher_id=4,
        on_date=date(2026, 12, 3),
        on_time=time(15, 0, 0),
        handoff=False,
    )


    async def main():
        response = None
        conf = {'configurable': {'thread_id': 'dev-test'}}
        print('-' * 10)
        while msg := input():
            if not response:
                response = await graph.ainvoke({'lesson': booking, 'wants_booking': True}, conf)
            else:
                response = await graph.ainvoke({'messages': HumanMessage(msg)}, conf)

            response['messages'][-1].pretty_print()
        print('-' * 10)
        pprint(response)


    asyncio.run(main())
