import zlib
from types import TracebackType

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.repositories import ConfigRepo, ClientRepo, TeacherRepo, InboxRepo, OutboxRepo


class UnitOfWork:
    config: ConfigRepo
    clients: ClientRepo
    teachers: TeacherRepo
    inbox: InboxRepo
    outbox: OutboxRepo

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession

    async def __aenter__(self) -> 'UnitOfWork':
        self._session = self._session_factory()
        self.config = ConfigRepo(self._session)
        self.clients = ClientRepo(self._session)
        self.teachers = TeacherRepo(self._session)
        self.inbox = InboxRepo(self._session)
        self.outbox = OutboxRepo(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None
    ) -> None:
        if exc_type:
            await self.rollback()
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def get_advisory_lock(self, key: str) -> bool:
        """Взять лок по ключу, без ожидания. True - лок взят, False - занят."""
        lid = zlib.crc32(key.encode())
        result = await self._session.execute(text('SELECT pg_try_advisory_xact_lock(:lid)'), {'lid': lid})
        return bool(result.scalar())
