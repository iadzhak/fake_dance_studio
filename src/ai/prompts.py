from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from langchain.agents.middleware import dynamic_prompt, ModelRequest

from src.core.settings import Settings
from src.repositories.teacher import TeacherRepo
from src.dependencies import container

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


BOOKING_PROMPT = '''
Ты ассистент администратора танцевальной студии. Ты помогаешь клиентам записаться на урок.

Определи к какому преподавателю и на какой день хочет записаться клиент.
Проверь расписание преподавателя на этот день. Сначала предлагаем варианты best. other используем как запасные.
Когда предлагаешь клиенту время предлагай не более 3 вариантов за раз.
Уточни у клиента другое время/день если требуется.
Запиши на урок. По завершению всех записей вызови finish_booking.

Передай запрос администратору в случае:
- не знаешь что делать
- не получается записать
- преподавателя/даты/длительности нет в списке
- нужен постоянный/повторяющийся урок
- вопрос не про запись на урок

Пример:
- Завтра у Сергея есть время?
- Да. Завтра есть время в 15:45 и 19:15
- А по раньше часов в 15 можно?
- Да, можно в 15:00, записываю?
- Да!

Длительности уроков: 
- 1 урок: {one_lesson_duration}
- 2 урока: {two_lesson_duration}

Список преподавателей и их id:
{teachers}

Календарь доступных дат: {dates}

Сегодня: {today}
'''


@dynamic_prompt
async def build_prompt(request: ModelRequest):
    async with container() as c:
        teacher_repo = await c.get(TeacherRepo)
        teacher_mappings = await teacher_repo.get_id_mapper(for_booking=True)
        teachers = [f'- ID {k}: {v}' for k, v in teacher_mappings.items()]

        settings = await c.get(Settings)
        duration = settings.lesson_minutes

        today = datetime.now(tz=ZoneInfo(settings.tz_name))
        days = (pretty_day(today + timedelta(days=i), False) for i in range(settings.book_ahead_days))

    return BOOKING_PROMPT.format(
        teachers='\n'.join(teachers),
        one_lesson_duration=pretty_duration(duration),
        two_lesson_duration=pretty_duration(2 * duration),
        dates=', '.join(days),
        today=pretty_day(today),
    )


if __name__ == '__main__':
    import asyncio

    print(asyncio.run(build_prompt(None)))
