from datetime import datetime
from typing import AsyncIterator, Awaitable, Callable

from aiogoogle import Aiogoogle
from aiogoogle.auth.creds import ClientCreds, UserCreds

from src.domain import Lesson, GoogleAuthError
from src.integrations.google_calendar.errors import translate_errors
from src.core.metrics import google_api_calls_total

MAX_RESULTS = 250  # максимум, который отдаёт Google за один запрос

CredsRefreshedCallback = Callable[[dict], Awaitable[None]]


class GoogleCalendarAPI:
    def __init__(
        self,
        calendar_id: str,
        user_creds: dict,
        client_creds: dict,
        on_creds_refreshed: CredsRefreshedCallback | None = None,
    ) -> None:
        self._calendar_id = calendar_id
        if not user_creds.get('access_token') and not user_creds.get('refresh_token'):
            raise GoogleAuthError('Google-креды не найдены. Пройдите авторизацию через /google/auth.')
        self._user_creds = UserCreds(**user_creds)
        self._client_creds = ClientCreds(**client_creds)
        self._on_creds_refreshed = on_creds_refreshed

    async def _refresh_creds(self, aiogoogle: Aiogoogle) -> None:
        """Обновляет access_token, если он истёк, и сохраняет новые креды через колбэк."""
        if not self._user_creds.get('refresh_token'):
            return
        with translate_errors():
            refreshed, creds = await aiogoogle.oauth2.refresh(self._user_creds, self._client_creds)
        if not refreshed:
            return
        self._user_creds = UserCreds(**creds)
        if self._on_creds_refreshed is not None:
            await self._on_creds_refreshed(dict(self._user_creds))

    async def get_events_iter(self, time_min: datetime, time_max: datetime) -> AsyncIterator[Lesson]:
        async with Aiogoogle(user_creds=self._user_creds, client_creds=self._client_creds) as aiogoogle:
            await self._refresh_creds(aiogoogle)
            with translate_errors():
                calendar = await aiogoogle.discover('calendar')
            page_token = None
            while True:
                with translate_errors():
                    response = await aiogoogle.as_user(
                        calendar.events.list(
                            calendarId=self._calendar_id,
                            maxResults=MAX_RESULTS,
                            orderBy='startTime',
                            singleEvents=True,
                            timeMin=time_min.isoformat(),
                            timeMax=time_max.isoformat(),
                            pageToken=page_token,
                        ),
                        user_creds=self._user_creds,
                    )
                    google_api_calls_total.inc()
                for item in response.get('items', []):
                    yield Lesson.from_google_dict(item)
                page_token = response.get('nextPageToken')
                if not page_token:
                    break

    async def create_event(
        self,
        start: datetime,
        end: datetime,
        summary: str,
        description: str | None = None,
        color_id: str | None = None
    ):
        async with Aiogoogle(user_creds=self._user_creds, client_creds=self._client_creds) as aiogoogle:
            await self._refresh_creds(aiogoogle)
            with translate_errors():
                calendar = await aiogoogle.discover('calendar')
                response = await aiogoogle.as_user(
                    calendar.events.insert(
                        calendarId=self._calendar_id,
                        json={
                            'start': {'dateTime': start.isoformat()},
                            'end': {'dateTime': end.isoformat()},
                            'colorId': color_id,
                            'summary': summary,
                            'description': description,
                        }
                    ),
                    user_creds=self._user_creds,
                )
                return response
