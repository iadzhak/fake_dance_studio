from dataclasses import dataclass
from datetime import datetime, timedelta, time, tzinfo
from typing import Literal, Callable
from zoneinfo import ZoneInfo

from src.domain.lesson import Lesson


def ceil_to_minute(dt: datetime, minute_mod: int) -> datetime:
    minutes = dt.minute
    remainder = minutes % minute_mod
    if remainder == 0:
        return dt.replace(second=0, microsecond=0)
    extra = minute_mod - remainder
    return dt.replace(second=0, microsecond=0) + timedelta(minutes=extra)


def floor_to_minute(dt: datetime, minute_mod: int) -> datetime:
    minutes = dt.minute
    remainder = minutes % minute_mod
    if remainder == 0:
        return dt.replace(second=0, microsecond=0)
    extra = remainder
    return dt.replace(second=0, microsecond=0) - timedelta(minutes=extra)


def make_rank(
    n: int,
    best_rank: Literal['first', 'last', 'both'],
    func_rank: Callable[[int], float] = lambda x: round(1 / x, 2)

):
    match best_rank:
        case 'first':
            return [func_rank(i) for i in range(1, n + 1)]
        case 'last':
            return [func_rank(i) for i in range(n, 0, -1)]
        case 'both':
            mid = n // 2
            if n % 2 == 0:
                return [func_rank(i) for i in range(1, mid + 1)] + [func_rank(i) for i in range(mid, 0, -1)]
            else:
                return [func_rank(i) for i in range(1, mid + 1)] + [func_rank(i) for i in range(mid + 1, 0, -1)]


@dataclass(frozen=True)
class RankedSlot:
    """Свободный слот времени. Rank=1 - самый релевантный."""
    datetime: datetime
    rank: float

    def to_dict(self) -> dict:
        return {
            'datetime': self.datetime.isoformat(),
            'rank': self.rank,
        }


@dataclass(frozen=True)
class WorkingHours:
    """Рабочие часы."""
    start: time
    end: time


@dataclass(frozen=True)
class ScheduleConfig:
    """Настройка рабочих часов, длительности урока и шага слотов."""
    working_hours: WorkingHours
    lesson_duration: timedelta
    slot_step: timedelta
    tz: ZoneInfo


class SlotCalculator:
    def __init__(
        self,
        config: ScheduleConfig
    ) -> None:
        self._config = config

    def _get_ranked_time(self, start: datetime, end: datetime, best_rank: Literal['first', 'last', 'both']) -> list[
        RankedSlot]:
        tmp = []
        current = start
        while current <= end:
            tmp.append(current)
            current += self._config.slot_step
        ranks = make_rank(len(tmp), best_rank)
        return [RankedSlot(datetime=dt, rank=r) for dt, r in zip(tmp, ranks)]

    def _localize(self, dt: datetime) -> datetime:
        """Event.start/end из Google tz-aware (у all-day событий - naive): приводим к зоне студии."""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=self._config.tz)
        return dt.astimezone(self._config.tz)

    def calculate_relevant_slots(self, events: list[Lesson], lessons: int = 1) -> list[RankedSlot]:
        """Возвращает список свободных слотов на день с релевантностью.
        Используется день первого события, если передан список за несколько дней, остальные будут отброшены.
        """
        tz = self._config.tz
        sorted_events = sorted(
            ((self._localize(e.start), self._localize(e.end)) for e in events), key=lambda x: x[0]
        )
        if not sorted_events:
            return []
        on_date = sorted_events[0][0].date()
        sorted_events = [e for e in sorted_events if e[0].date() == on_date]

        open_time = datetime.combine(on_date, self._config.working_hours.start, tzinfo=tz)
        close_time = datetime.combine(on_date, self._config.working_hours.end, tzinfo=tz)

        current = open_time
        intervals = []
        for ev_start, ev_end in sorted_events:
            if ev_start > current:
                intervals.append((current, ev_start))
            current = max(current, ev_end)
        if current < close_time:
            intervals.append((current, close_time))

        results = []
        lesson_time = self._config.lesson_duration * lessons
        minute_mod = int(self._config.slot_step.total_seconds() // 60) or 1
        for start, end in intervals:
            if start == open_time:
                best_rank = 'last'
            elif end == close_time:
                best_rank = 'first'
            else:
                best_rank = 'both'
            results.extend(
                self._get_ranked_time(
                    start=ceil_to_minute(start, minute_mod),
                    end=floor_to_minute(end - lesson_time, minute_mod),
                    best_rank=best_rank
                )
            )

        return results

    def calculate_desired_slots(self, dt: datetime) -> list[RankedSlot]:
        start_working = datetime.combine(dt.date(), self._config.working_hours.start, self._config.tz)
        end_working = datetime.combine(dt.date(), self._config.working_hours.end, self._config.tz)
        before = self._get_ranked_time(start_working, floor_to_minute(dt.replace(tzinfo=self._config.tz), 15), 'last')
        after = self._get_ranked_time(floor_to_minute(dt.replace(tzinfo=self._config.tz), 15), end_working, 'first')
        return before[:-1] + after

    def calculate_best_slots(self, teacher: list[RankedSlot], client: list[RankedSlot]) -> list[RankedSlot]:
        t = c = 0
        result = []
        while t < len(teacher) and c < len(client):
            if teacher[t].datetime > client[c].datetime:
                c += 1
                continue
            if client[c].datetime > teacher[t].datetime:
                t += 1
                continue
            result.append(
                RankedSlot(
                    datetime=teacher[t].datetime,
                    rank=round(
                        (teacher[t].rank * 2 + client[c].rank) / 2,
                        2
                    )
                )
            )
            c += 1
            t += 1
        return result

    def get_best_slots(self, teacher: list[RankedSlot], client: datetime) -> list[RankedSlot]:
        """Ближайший оптимальный слот до и ближайший после желаемого времени."""
        filtered = filter(lambda x: x.rank == 1, teacher)
        best = [None, None]
        for s in sorted(filtered, key=lambda x: x.datetime):
            if client > s.datetime:
                best[0] = s
            elif best[1] is None:
                best[1] = s
        return [s for s in best if s is not None]
