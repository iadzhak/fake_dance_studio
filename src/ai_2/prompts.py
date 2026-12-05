from datetime import datetime, timedelta

from langchain.agents.middleware import dynamic_prompt

from src.ai_2.deps import inject, UowDep, SettingsDep
from src.ai.clock import now

WEEKDAYS = ['пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс']


def pretty_day(d: datetime, with_time: bool = True) -> str:
    fmt = '%d.%m.%Y'
    if with_time:
        fmt += ' %H:%M'
    return f'{WEEKDAYS[d.weekday()]} {d.strftime(fmt)}'


def pretty_duration(duration: int) -> str:
    hours = duration // 60
    minutes = duration % 60
    result = []
    if hours > 0:
        result.append(f'{hours} ч.')
    if minutes > 0:
        result.append(f'{minutes} мин.')
    return ' '.join(result)


PROMPT_CHANGES = '''
Проанализируй диалог клиента с танцевальной студией и верни актуальные параметры записи на текущий момент.
Учитывай весь диалог. Более поздние решения клиента заменяют предыдущие.

Правила:
- Извлекай только явно указанные или однозначно согласованные параметры.
- Предложение студии не считается выбором клиента, пока клиент его не принял.
- Если клиент изменил параметр, используй новое значение.
- Запись считается подтверждённой, если клиент явно или по смыслу согласился на предложение студии оформить её.
- При изменении параметров предыдущее подтверждение теряет силу.

Преподаватели:
{teachers}

Длительности уроков:
- 1 урок: {one_lesson_duration}
- 2 урока: {two_lesson_duration}

Даты: {days}

Сегодня: {today}
'''


@dynamic_prompt
@inject
async def build_prompt(
    request,
    uow: UowDep,
    settings: SettingsDep
) -> str:
    async with uow:
        teacher_mappings = await uow.teachers.get_id_mapper(for_booking=True)
    teacher_mappings[0] = 'Другой'
    teachers = [f'- ID {k}: {v}' for k, v in teacher_mappings.items()]
    today = now()
    days = (pretty_day(today + timedelta(days=i), False) for i in range(settings.book_ahead_days))
    return PROMPT_CHANGES.format(
        teachers='\n'.join(teachers),
        one_lesson_duration=pretty_duration(settings.lesson_minutes),
        two_lesson_duration=pretty_duration(settings.lesson_minutes * 2),
        days=','.join(days),
        today=pretty_day(today, True),
    )
