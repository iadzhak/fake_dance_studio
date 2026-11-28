from starlette_admin import I18nConfig
from starlette_admin.contrib.sqla import Admin
from starlette_admin.i18n import SUPPORTED_LOCALES

from src.models.teacher import TeacherORM
from src.core.db import SessionLocal
from src.core.settings import settings
from src.admin.views import TeacherView

admin = Admin(
    SessionLocal,
    i18n_config=I18nConfig(
        default_locale='ru',
        language_switcher=SUPPORTED_LOCALES
    ),
    secret_key=settings.secret_key
)

admin.add_view(TeacherView(TeacherORM))
