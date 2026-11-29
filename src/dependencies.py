from datetime import timedelta
from typing import AsyncIterator
from zoneinfo import ZoneInfo

from dishka import Provider, Scope, provide, make_async_container

from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.client import ClientRepo
from src.core.settings import Settings
from src.services.slots_service import SlotCalculator, WorkingHours, ScheduleConfig
from src.services.booking_service import BookingService, BookingConf
from src.core.db import SessionLocal
from src.repositories.config import ConfigRepo
from src.repositories.teacher import TeacherRepo
from src.integrations.google_calendar.client import GoogleCalendarAPI
from src.uow import UnitOfWork


class DIP(Provider):
    @provide(scope=Scope.APP)
    def provide_settings(self) -> Settings:
        return Settings()

    @provide(scope=Scope.APP)
    def provide_slot_calculator(self, s: Settings) -> SlotCalculator:
        conf = ScheduleConfig(
            working_hours=WorkingHours(
                start=s.work_start, end=s.work_end
            ),
            lesson_duration=timedelta(minutes=s.lesson_minutes),
            slot_step=timedelta(minutes=s.slot_step_minutes),
            tz=ZoneInfo(s.tz_name),
        )
        return SlotCalculator(conf)

    @provide(scope=Scope.REQUEST)
    async def provide_session(self) -> AsyncIterator[AsyncSession]:
        async with SessionLocal() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                raise e

    @provide(scope=Scope.REQUEST)
    def provide_conf_repo(self, session: AsyncSession) -> ConfigRepo:
        return ConfigRepo(session)

    @provide(scope=Scope.REQUEST)
    def provide_teacher_repo(self, session: AsyncSession) -> TeacherRepo:
        return TeacherRepo(session)

    @provide(scope=Scope.REQUEST)
    async def provide_calendar(self, s: Settings, c: ConfigRepo) -> GoogleCalendarAPI:
        conf = await c.get_config()
        return GoogleCalendarAPI(
            calendar_id=s.calendar_id,
            user_creds=conf.google_user_creds,
            client_creds=s.google_client_creds,
            on_creds_refreshed=c.set_google_creds
        )

    @provide(scope=Scope.REQUEST)
    async def provide_booking_service(
        self,
        calendar: GoogleCalendarAPI,
        calculator: SlotCalculator,
        settings: Settings
    ) -> BookingService:
        conf = BookingConf.make_conf(
            tz_name=settings.tz_name,
            min_booking_hours=settings.min_time_ahead_hours,
            max_booking_days=settings.book_ahead_days
        )
        return BookingService(calendar, calculator, conf)

    @provide(scope=Scope.REQUEST)
    async def provide_client_repo(self, session: AsyncSession) -> ClientRepo:
        return ClientRepo(session)

    @provide(scope=Scope.REQUEST)
    async def provide_uow(self) -> UnitOfWork:
        return UnitOfWork(SessionLocal)


container = make_async_container(DIP())
