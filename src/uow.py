from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.repositories import ConfigRepo, ClientRepo, TeacherRepo


class UnitOfWork:
    config: ConfigRepo
    clients: ClientRepo
    teachers: TeacherRepo

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession

    async def __aenter__(self) -> 'UnitOfWork':
        self._session = self._session_factory()
        self.config = ConfigRepo(self._session)
        self.clients = ClientRepo(self._session)
        self.teachers = TeacherRepo(self._session)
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
