from pathlib import Path

from starlette_admin import I18nConfig, DropDown
from starlette_admin.contrib.sqla import Admin
from starlette_admin.i18n import SUPPORTED_LOCALES

from src.models import TeacherORM, ClientORM, InboxORM, OutboxORM
from src.core.db import SessionLocal
from src.core.settings import settings
from src.admin.views import GoogleAuthView, ReportView, TeacherView, ClientView, NonEditableView

admin = Admin(
    SessionLocal,
    i18n_config=I18nConfig(
        default_locale='ru',
        language_switcher=SUPPORTED_LOCALES
    ),
    secret_key=settings.secret_key,
    templates_dir=str(Path(__file__).parent / 'templates'),
)

# Пункт основное
admin.add_view(ClientView(ClientORM))
admin.add_view(TeacherView(TeacherORM))
admin.add_view(ReportView())

# Пункт настройки
admin.add_view(
    DropDown(
        menu_label='Настройки',
        icon='fa-solid fa-gear',
        always_open=False,
        views=[
            GoogleAuthView()
        ]
    )
)

# Пункт разработчика
inbox_view = NonEditableView(InboxORM, menu_label='Inbox', display_name='Inbox', key='inbox')
outbox_view = NonEditableView(OutboxORM, menu_label='Outbox', display_name='Outbox', key='outbox')
admin.add_view(
    DropDown(
        menu_label='Инструменты',
        icon='fa-solid fa-screwdriver-wrench',
        always_open=False,
        views=[
            inbox_view,
            outbox_view
        ]
    )
)
