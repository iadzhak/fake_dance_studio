from datetime import datetime, time

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # GLOBAL
    tz_name: str = 'Europe/Moscow'
    secret_key: str
    debug: bool = False

    # GOOGLE API
    google_client_id: str
    google_client_secret: str
    google_scopes: list[str] = ['https://www.googleapis.com/auth/calendar']
    calendar_id: str

    @property
    def google_client_creds(self) -> dict:
        return {
            'client_id': self.google_client_id,
            'client_secret': self.google_client_secret
        }

    # POSTGRES
    postgres_host: str
    postgres_port: int
    postgres_user: str
    postgres_password: str
    postgres_db: str

    @property
    def db_url(self) -> str:
        return f'postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}'

    # AI
    groq_api_key: str
    groq_model: str

    yandex_api_key: str
    yandex_base_url: str
    yandex_model: str
    yandex_organization: str

    # SCHEDULE
    work_start: time  # WORK_START=10:00
    work_end: time  # WORK_END=22:00
    lesson_minutes: int = 45
    slot_step_minutes: int = 15
    handoff_minutes: int = 30  # сколько бот молчит после handoff / ответа админа
    min_time_ahead_hours: int = 5
    book_ahead_days: int = 10

    @field_validator('work_start', 'work_end', mode='before')
    @classmethod
    def _parse_hhmm(cls, v):
        if isinstance(v, str):
            return datetime.strptime(v.strip(), '%H:%M').time()
        return v

    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    # TG
    tg_api_id: str
    tg_api_hash: str
    tg_bot_token: str | None = None
    tg_session_name: str = 'client'


settings = Settings()
