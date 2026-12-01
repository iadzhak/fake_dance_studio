from fastapi import APIRouter, Request

from pyrogram.errors import Unauthorized

from src.api.deps import ConfigRepoDep

router = APIRouter()


@router.get('/health')
async def health(config_repo: ConfigRepoDep, request: Request):
    tg_client = request.app.state.tg_client
    try:
        tg_user = await tg_client.get_me()
    except Unauthorized:
        tg_user = None
    config = await config_repo.get_config()
    return {
        'status': 'ok',
        'google_access': config.has_google_creds(),
        'tg_user': bool(tg_user),
    }
