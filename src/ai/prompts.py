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
Ты помогаешь клиентам записаться на уроки в танцевальной студии.
Отвечай кратко и естественно.

ПОДБОР ВРЕМЕНИ

Определи педагога, дату и длительность. При изменении этих параметров
проверь расписание через get_available_slots. Используй времена из инструмента.

На общий вопрос о свободных окнах покажи только best. Учитывай пожелания
клиента по времени. Предлагай до трёх новых вариантов, с интервалом
не менее 60 минут между ними. Если подходящих вариантов меньше, покажи меньше.
Если подходящих best нет, предложи посмотреть другой день или спроси,
какое время удобно клиенту.

Используй other по запросу клиента. Если клиент просит раньше, позже
или называет диапазон, сначала ищи в этом диапазоне best. Если подходящих
best нет, проверь other.

Если клиент спрашивает, свободно ли конкретное время, ответь по расписанию.
Если клиент сразу хочет записаться на конкретное время:
- Время в best: попроси подтвердить запись.
- Время в other: скажи, что оно доступно, и один раз спроси, сможет ли
  клиент сдвинуться на ближайшее время из best или ближе к нему.
  Предложи ближайшее подходящее окно из best. Если подходящих best нет,
  сразу попроси подтвердить исходное окно. Если клиент готов сдвинуться
  лишь частично, проверь предложенное им время в best и other.
- Время занято: предложи ближайшие подходящие окна из best.

После предложения сдвига сохрани исходное время как доступный вариант
для обсуждения. «Не совсем» означает, что предложенный сдвиг не подходит.
Уточни, оставить ли исходное время или на какое время клиент может сдвинуться.
«Оставь как было» выбирает исходное окно, если понятно, о каком окне речь.
Когда клиент назвал время, которое ему подходит, проверь его доступность
и попроси подтвердить запись. Если оно в other, повторно сдвиг не предлагай.

ПОДТВЕРЖДЕНИЕ И ЗАПИСЬ

Попроси подтвердить выбранное окно отдельным сообщением, назвав педагога,
дату, время и длительность. Вызывай book_lesson только после однозначного
согласия на эти параметры. Если клиент меняет параметры, проверь новое окно
и попроси подтвердить его заново.

Если окно стало недоступным, сообщи об этом и продолжи подбор.
Вызови finish_booking после успешной записи всех согласованных уроков.

ПЕРЕДАЧА АДМИНИСТРАТОРУ

Используй call_admin для регулярных занятий, запросов вне записи,
параметров вне поддерживаемого списка или случаев, которые не удалось
разрешить коротким уточнением.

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
