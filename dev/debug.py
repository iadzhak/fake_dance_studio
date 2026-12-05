from dotenv import load_dotenv

load_dotenv()

import asyncio
from pprint import pprint


async def check_prompt():
    """Проверить промпт. Не работает когда функция задекорирована dynamic_prompt."""
    from src.ai_2.prompts import build_prompt
    print(await build_prompt())


async def parse_dialog():
    """Проверить извлечение данных из диалога."""
    from langchain.messages import HumanMessage, AIMessage

    from src.ai_2.agent import agent

    messages = [
        HumanMessage('Привет! Завтра у Сергея есть свободное время?'),
        AIMessage('Да. Завтра у Сергея есть время в 12:15 и 13:45'),
        HumanMessage('А в 14:00 можно на 1.5 часа?'),
        AIMessage('Записываю на сб 5.12 в 14:00 на 1 урок к Сергею?'),
        HumanMessage('Да')
    ]

    messages_2 = [
        HumanMessage('Привет! Можно на следующей неделе пн, вт к Сергею в 17?'),
        AIMessage(
            '1. Пн, 17:00 — свободно. Подтверждаете запись?\n2. Вт — Сергей не работает. Подобрать другой день?'),
        HumanMessage('Не надо, ток пн оставим тогда.')
    ]

    messages_3 = [HumanMessage('Завтра в 15:00 есть время потанцевать?')]

    messages_4 = [HumanMessage('Думаю о танцах все время, можно позаниматься у вас?')]

    response = await agent.ainvoke({'messages': messages_4})
    for m in response['messages']:
        m.pretty_print()


async def create_event():
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from src.dependencies import container
    from src.integrations.google_calendar.client import GoogleCalendarAPI

    async with container() as c:
        calendar = await c.get(GoogleCalendarAPI)
        response = await calendar.create_event(
            start=datetime(2026, 12, 4, 15, tzinfo=ZoneInfo('Europe/Moscow')),
            end=datetime(2026, 12, 4, 16, tzinfo=ZoneInfo('Europe/Moscow')),
            summary='Test from Python',
            description='Oh my god!\nIt works =)',
            color_id='7'
        )
        # response = [e async for e in calendar.get_events_iter(
        #     time_min=datetime(2026, 12, 4, tzinfo=ZoneInfo('Europe/Moscow')),
        #     time_max=datetime(2026, 12, 5, tzinfo=ZoneInfo('Europe/Moscow')),
        # )]
        pprint(response)


async def main():
    await create_event()


if __name__ == '__main__':
    asyncio.run(main())
