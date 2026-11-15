from fastapi import APIRouter

from src.api.deps import ConfigRepoDep
from src.core.settings import settings

router = APIRouter()


@router.get('/health')
async def health(config_repo: ConfigRepoDep):
    config = await config_repo.get_config()
    return {
        'status': 'ok',
        'google_access': config.is_google_valid(settings.tz_name)
    }
