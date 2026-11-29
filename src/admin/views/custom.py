from datetime import datetime
from zoneinfo import ZoneInfo

from starlette.requests import Request
from starlette.responses import Response
from starlette_admin import CustomView
from starlette_admin.contrib.sqla import ModelView
from starlette_admin.routing import route

from src.core.db import SessionLocal
from src.core.settings import settings
from src.repositories.config import ConfigRepo


def _app_prefix(request: Request) -> str:
    """Префикс основного приложения: root_path админки (например, '/admin') без последнего сегмента."""
    return request.scope.get('root_path', '').rsplit('/', 1)[0]


class ReportView(CustomView):
    path = '/report'
    route_name = 'report'
    menu_label = 'Отчёт'
    icon = 'fa-solid fa-file-excel'

    @route('')
    async def index(self, request: Request) -> Response:
        prefix = _app_prefix(request)
        return self._admin._template_response(
            request=request,
            name='report.html',
            context={
                'title': self.title(request),
                'report_url': f'{prefix}/reports',
                'google_page_url': f"{request.scope.get('root_path', '')}{GoogleAuthView.path}",
                'today': datetime.now(ZoneInfo(settings.tz_name)).date().isoformat(),
            },
        )


class GoogleAuthView(CustomView):
    path = '/google'
    route_name = 'google'
    menu_label = 'Google'
    icon = 'fa-brands fa-google'

    @route('')
    async def index(self, request: Request) -> Response:
        async with SessionLocal() as session:
            config = await ConfigRepo(session).get_config()
        return self._admin._template_response(
            request=request,
            name='google.html',
            context={
                'title': self.title(request),
                'has_google_creds': config.has_google_creds(),  # TODO: implement real check with test api request
                'google_auth_url': f'{_app_prefix(request)}/google/auth',
            },
        )


class NonEditableView(ModelView):
    def can_create(self, request: Request) -> bool:
        return settings.debug

    def can_edit(self, request: Request) -> bool:
        return settings.debug

    def can_delete(self, request: Request) -> bool:
        return settings.debug
