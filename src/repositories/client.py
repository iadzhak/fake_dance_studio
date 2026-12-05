from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from src.models import ClientORM
from src.domain.client import Client


class ClientRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_tg(self, tg_id: int) -> Client | None:
        """Найти клиента по @telegram."""
        stmt = select(ClientORM).where(ClientORM.tg_id == tg_id)
        result = await self._session.execute(stmt)
        client = result.scalars().first()
        return _construct(client) if client else None

    async def create_with_tg(
        self,
        tg_id: int,
        name: str | None = None,
        surname: str | None = None,
        phone: str | None = None,
    ) -> Client | None:
        """Идемпотентное создание клиента по @telegram."""
        stmt = insert(ClientORM).values(
            name=name,
            surname=surname,
            phone=phone,
            tg_id=tg_id
        ).on_conflict_do_nothing().returning(ClientORM)
        result = await self._session.execute(stmt)
        await self._session.flush()
        client = result.scalars().first()
        return _construct(client) if client else await self.get_by_tg(tg_id)


def _construct(client: ClientORM) -> Client:
    return Client(
        id=client.id,
        name=client.name,
        surname=client.surname,
        phone=client.phone,
        tg_id=client.tg_id,
        ai_response=client.ai_response,
    )
