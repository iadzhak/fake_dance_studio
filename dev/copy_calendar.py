import asyncio
import argparse
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


async def main(_from: str, _to: str, days: int) -> None:
    from src.dependencies import container
    from src.repositories import ConfigRepo
    from src.core.settings import settings
    from src.integrations.google_calendar.client import GoogleCalendarAPI

    print(f'Copying from {_from!r} to {_to!r} {days} days starting from today...')

    async with container() as c:
        config_repo = await c.get(ConfigRepo)
        config = await config_repo.get_config()

        calendar_from = GoogleCalendarAPI(
            calendar_id=_from,
            user_creds=config.google_user_creds,
            client_creds=settings.google_client_creds
        )

        calendar_to = GoogleCalendarAPI(
            calendar_id=_to,
            user_creds=config.google_user_creds,
            client_creds=settings.google_client_creds
        )
        today = date.today()
        copy_from = datetime.combine(today, time.min, tzinfo=ZoneInfo(settings.tz_name))
        copy_to = datetime.combine(today + timedelta(days=days), time.max, tzinfo=ZoneInfo(settings.tz_name))

        print('Wait a minute please...')

        total = 0
        async for event in calendar_from.get_events_iter(time_min=copy_from, time_max=copy_to):
            await calendar_to.create_event(
                start=event.start,
                end=event.end,
                summary=event.summary,
                color_id=str(event.colorId) if event.colorId else None,
            )
            total += 1

        print(f'Done. {total} events copied')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        prog='Copy google calendar',
        description='Helpful script to copy events from one google calendar to another.'
    )
    parser.add_argument('calendar_from', type=str)
    parser.add_argument('calendar_to', type=str)
    parser.add_argument('-d', '--days', default=7, type=int)
    args = parser.parse_args()
    asyncio.run(main(args.calendar_from, args.calendar_to, args.days))
