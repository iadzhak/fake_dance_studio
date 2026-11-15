from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # GLOBAL
    tz_name: str = 'Europe/Moscow'
    secret_key: str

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

    model_config = SettingsConfigDict(env_file='.env')


settings = Settings()
