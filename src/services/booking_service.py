from dataclasses import dataclass
from datetime import date, time, timedelta, datetime
from typing import NamedTuple
from zoneinfo import ZoneInfo

from src.domain import Lesson
from src.services.slots_service import SlotCalculator
from src.integrations.google_calendar.client import GoogleCalendarAPI


class Availability(NamedTuple):
    available: bool
    suggestions: None | list[datetime]
    question_to_client: str | None


@dataclass(frozen=True)
class AvailableSlots:
    best: list[str]
    other: list[str]


@dataclass
class BookingConf:
    tz: ZoneInfo
    min_booking_time: timedelta
    max_booking_time: timedelta

    @classmethod
    def make_conf(cls, tz_name: str, min_booking_hours: int, max_booking_days: int) -> 'BookingConf':
        return cls(
            tz=ZoneInfo(tz_name),
            min_booking_time=timedelta(hours=min_booking_hours),
            max_booking_time=timedelta(days=max_booking_days),
        )


class BookingService:
    def __init__(
        self,
        calendar: GoogleCalendarAPI,
        calculator: SlotCalculator,
        conf: BookingConf
    ):
        self._calendar = calendar
        self._calculator = calculator
        self._conf = conf

    def _now(self) -> datetime:
        return datetime.now(tz=self._conf.tz)

    async def _get_events(self, teacher_id: int, on_date: date) -> list[Lesson]:
        min_limit = self._now() + self._conf.min_booking_time
        start = datetime.combine(on_date, time.min).replace(tzinfo=self._conf.tz)
        end = datetime.combine(on_date, time.max).replace(tzinfo=self._conf.tz)

        return [
            event
            async for event in
            self._calendar.get_events_iter(start, end)
            if event.colorId == teacher_id and event.start > min_limit
        ]

    async def get_available_slots(self, teacher_id: int, on_date: date, lessons: int) -> AvailableSlots:
        events = await self._get_events(teacher_id, on_date)

        slots = self._calculator.calculate_relevant_slots(events, lessons)
        best = [s.datetime.isoformat() for s in slots if s.rank == 1]
        other = [s for s in slots if s.rank != 1]
        other.sort(key=lambda x: -x.rank)
        other = [o.datetime.isoformat() for o in other]
        return AvailableSlots(
            best=best,
            other=other[:7],
        )

    async def get_available_time(self, teacher_id: int, on_date: date, lessons: int):
        events = await self._get_events(teacher_id, on_date)
        slots = self._calculator.calculate_relevant_slots(events, lessons)
        best = [s.datetime.time() for s in slots if s.rank == 1]
        other = [s.datetime.time() for s in slots if s.rank != 1]
        return best, other

    async def check_availability(self, teacher_id: int, on_datetime: datetime, lessons: int) -> bool:
        events = await self._get_events(teacher_id, on_datetime.date())
        slots = self._calculator.calculate_relevant_slots(events, lessons)
        return on_datetime.replace(tzinfo=self._conf.tz) in [s.datetime for s in slots]

    async def book(self, teacher_id: int, start: datetime, lessons: int) -> str:
        """Мок записи: событие в календарь пока не создаётся."""
        return f'[MOCK] booked teacher_id={teacher_id} start={start.isoformat()} lessons={lessons}'
