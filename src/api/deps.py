from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.teacher import TeacherRepo
from src.core.db import get_session
from src.repositories.config import ConfigRepo
from src.core.settings import settings
from src.integrations.google_calendar.client import GoogleCalendarAPI
from src.reports.xlsx_builder import Report
from src.services.report_service import ReportService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_config_repo(session: SessionDep):
    return ConfigRepo(session)


async def get_teacher_repo(session: SessionDep):
    return TeacherRepo(session)


ConfigRepoDep = Annotated[ConfigRepo, Depends(get_config_repo)]
TeacherRepoDep = Annotated[TeacherRepo, Depends(get_teacher_repo)]


async def get_report_service(
    config_repo: ConfigRepoDep,
    teacher_repo: TeacherRepoDep,
):
    async def save_google_creds_callback(google_creds):
        await config_repo.set_google_creds(google_creds)
        await config_repo.commit()

    config = await config_repo.get_config()
    teacher_mapper = await teacher_repo.get_id_mapper()
    calendar = GoogleCalendarAPI(
        calendar_id=settings.calendar_id,
        user_creds=config.google_user_creds,
        client_creds=settings.google_client_creds,
        on_creds_refreshed=save_google_creds_callback,
    )
    return ReportService(calendar, Report(teacher_mapper))


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
