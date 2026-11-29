from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from src.domain import Config
from src.models import ConfigORM


class ConfigRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_config(self) -> Config:
        google_user_creds = await self._session.get(ConfigORM, 'google_user_creds')
        return Config(
            google_user_creds=google_user_creds.payload if google_user_creds else {}
        )

    async def set_google_creds(self, google_creds: dict):
        stmt = insert(ConfigORM).values(id='google_user_creds', payload=google_creds)
        stmt = stmt.on_conflict_do_update(
            index_elements=['id'],
            set_={'payload': stmt.excluded.payload}
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def commit(self) -> None:
        await self._session.commit()
