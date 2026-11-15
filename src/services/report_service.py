from datetime import datetime

from src.integrations.google_calendar.client import GoogleCalendarAPI
from src.reports.xlsx_builder import Report


class ReportService:
    def __init__(self, calendar: GoogleCalendarAPI, builder: Report):
        self._calendar = calendar
        self._builder = builder

    async def get_report(self, start: datetime, end: datetime) -> bytes:
        events = [
            event async for event in
            self._calendar.get_events_iter(start, end)
        ]
        return self._builder.make_xlsx(events)
