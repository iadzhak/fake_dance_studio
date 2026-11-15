from starlette_admin.contrib.sqla import Admin

from src.core.db import SessionLocal
from src.core.settings import settings

admin = Admin(
    SessionLocal,
    secret_key=settings.secret_key
)
