from fastapi import APIRouter

from src.api.deps import ConfigRepoDep

router = APIRouter()


@router.get('/health')
async def health(config_repo: ConfigRepoDep):
    config = await config_repo.get_config()
    return {
        'status': 'ok',
        'google_access': config.has_google_creds()
    }
