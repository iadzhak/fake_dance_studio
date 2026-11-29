from aiogoogle import Aiogoogle
from aiogoogle.auth.creds import ClientCreds
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, JSONResponse, PlainTextResponse

from src.api.deps import ConfigRepoDep
from src.core.settings import settings
from src.integrations.google_calendar.errors import translate_errors

router = APIRouter()

GOOGLE_CALLBACK = 'google_callback'

aiogoogle = Aiogoogle()


@router.get('/auth')
async def authorize(request: Request):
    client_creds = ClientCreds(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=settings.google_scopes,
        redirect_uri=str(request.url_for(GOOGLE_CALLBACK)),
    )
    client_creds.redirect_uri = str(request.url_for(GOOGLE_CALLBACK))

    uri = aiogoogle.oauth2.authorization_url(
        client_creds=client_creds,
        access_type='offline',  # иначе Google не выдаёт refresh_token
        prompt='consent',
    )
    return RedirectResponse(uri)


@router.get('/callback', name=GOOGLE_CALLBACK)
async def callback(
    request: Request,
    config_repo: ConfigRepoDep,
    code: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    if error is not None:
        return JSONResponse(
            status_code=400,
            content={
                'error': error,
                'error_description': error_description,
            },
        )

    client_creds = ClientCreds(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=settings.google_scopes,
        redirect_uri=str(request.url_for(GOOGLE_CALLBACK)),
    )

    if code is not None:
        with translate_errors():
            full_user_creds = await aiogoogle.oauth2.build_user_creds(
                grant=code,
                client_creds=client_creds
            )

        await config_repo.set_google_creds(dict(full_user_creds))
        await config_repo.commit()
        return PlainTextResponse('Авторизация прошла успешно. Можно продолжать пользоваться.')

    return PlainTextResponse('Ошибка приложения. Не удалось пройти авторизацию в Google Calendar.')
