__all__ = ['router']

from fastapi import APIRouter

from src.api.routers.google import router as google_router
from src.api.routers.health import router as health_router
from src.api.routers.reports import router as reports_router
from src.api.routers.metrics import router as metrics_router

router = APIRouter()
router.include_router(
    google_router,
    prefix='/google',
    tags=['Google']
)
router.include_router(
    health_router,
    tags=['Health & Metrics']
)
router.include_router(
    reports_router,
    prefix='/reports',
    tags=['Reports']
)
router.include_router(
    metrics_router,
    tags=['Health & Metrics']
)
