from datetime import datetime, timedelta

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
Текущая заявка: {current}
Последний вопрос: {last_question}
Преподаватели:
{teachers}
Длительности уроков:
- 1 урок: {one_lesson_duration}
- 2 урока: {two_lesson_duration}
Даты: {days}
Сегодня: {today}
Разбери последнюю реплику клиента о записи на одно занятие.
Извлекай только явно запрошенные изменения из реплики клиента.
Текущая заявка и последний вопрос нужны для понимания контекста.
Для неизменённых полей возвращай null. Не копируй значения из заявки.
Однозначную дату верни в ISO-формате с учётом даты студии.
При явном снятии ограничения по времени укажи clear_time=true.

«Не совсем», «не подходит» после предложения времени — reject_options.
«Давайте в 19:15» или «19:15» в ответ на вопрос о выборе времени —
request_booking с on_time=19:15.
«Оставьте исходное время» после предложения сдвига — keep_original_time.
«А 19:15 свободно?» или «А завтра?» — check_availability.
Если смысл неоднозначен, например «да» после списка окон, верни handoff.
'''


async def build_prompt_changes(
    current: str,
    teacher_mappings: dict[int, str],
    lesson_duration: int,
    book_ahead: int,
    last_question: str | None = None,
) -> str:
    teachers = [f'- ID {k}: {v}' for k, v in teacher_mappings.items()]
    today = now()
    days = (pretty_day(today + timedelta(days=i), False) for i in range(book_ahead))
    return PROMPT_CHANGES.format(
        current=current,
        last_question=last_question or 'Вопрос ещё не задан',
        teachers='\n'.join(teachers),
        one_lesson_duration=pretty_duration(lesson_duration),
        two_lesson_duration=pretty_duration(lesson_duration * 2),
        days=','.join(days),
        today=pretty_day(today, True),
    )
