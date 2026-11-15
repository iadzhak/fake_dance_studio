from datetime import date, timedelta, datetime
from typing import Self, Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Response, Query
from pydantic import BaseModel, model_validator, Field

from src.api.deps import ReportServiceDep
from src.core.settings import settings

router = APIRouter()


class ReportRequest(BaseModel):
    start: date = Field(example=(date.today() - timedelta(days=2)).isoformat())
    end: date = Field(example=date.today().isoformat())

    @model_validator(mode='after')
    def check_max_period(self) -> Self:
        if self.start >= self.end:
            raise ValueError('Некорректные даты.')
        if self.end - self.start > timedelta(days=7):
            raise ValueError('Максимальный период 7 дней.')
        return self

    def get_name(self) -> str:
        return f'{self.start.isoformat()}_{self.end.isoformat()}_'


@router.get('')
async def get_report(dates: Annotated[ReportRequest, Query()], service: ReportServiceDep):
    start = datetime.combine(dates.start, datetime.min.time()).replace(tzinfo=ZoneInfo(settings.tz_name))
    end = datetime.combine(dates.end, datetime.max.time()).replace(tzinfo=ZoneInfo(settings.tz_name))
    file_bytes = await service.get_report(start, end)
    return Response(
        content=file_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
        headers={
            "Content-Disposition": f"attachment; filename=\"{dates.get_name()}report.xlsx\""
        }
    )
