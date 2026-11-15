from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.db import get_session
from src.repositories.config import ConfigRepo
from src.core.settings import settings
from src.integrations.google_calendar.client import GoogleCalendarAPI
from src.reports.xlsx_builder import Report
from src.services.report_service import ReportService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_config_repo(session: SessionDep):
    return ConfigRepo(session)


ConfigRepoDep = Annotated[ConfigRepo, Depends(get_config_repo)]


async def get_report_service(config_repo: ConfigRepoDep):
    config = await config_repo.get_config()
    calendar = GoogleCalendarAPI(
        settings.calendar_id,
        config.google_creds,
        settings.google_client_creds,
        on_creds_refreshed=config_repo.set_google_creds,
    )
    return ReportService(calendar, Report())


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
