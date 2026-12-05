from dishka import FromDishka
from dishka.integrations.base import wrap_injection

from src.uow import UnitOfWork
from src.core.settings import Settings
from src.integrations.google_calendar.client import GoogleCalendarAPI
from src.dependencies import container


def inject(func):
    return wrap_injection(
        func=func,
        is_async=True,
        container_getter=lambda args, kwargs: container,
        manage_scope=True
    )


UowDep = FromDishka[UnitOfWork]
SettingsDep = FromDishka[Settings]
CalendarDep = FromDishka[GoogleCalendarAPI]
