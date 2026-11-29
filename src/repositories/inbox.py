from datetime import timedelta

from sqlalchemy import func, select, update, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from src.models import InboxORM
from src.domain.message_event import EventStatus


class InboxRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        messenger: str,
        chat_id: str,
        message_id: str,
        payload: dict
    ) -> None:
        """Идемпотентное создание входящего события."""
        stmt = insert(InboxORM).values(
            messenger=messenger,
            chat_id=chat_id,
            message_id=message_id,
            status=EventStatus.PENDING,
            payload=payload
        ).on_conflict_do_nothing()
        await self._session.execute(stmt)
        await self._session.flush()

    def _filter_pending(self, max_attempts: int):
        return or_(
            InboxORM.status == EventStatus.PENDING,
            and_(
                InboxORM.status == EventStatus.FAILED,
                InboxORM.attempts < max_attempts
            )
        )

    async def get_debounce_chat_ids(
        self,
        messenger: str,
        debounce: int = 10,
        limit: int = 10,
        max_attempts: int = 3
    ) -> list[str]:
        """Получить необработанные чаты мессенджера прошедших debounce filter."""
        stmt = select(InboxORM.chat_id).where(
            InboxORM.messenger == messenger,
            self._filter_pending(max_attempts)
        ).group_by(InboxORM.chat_id).having(
            func.max(InboxORM.created_at) <= func.now() - timedelta(seconds=debounce))
        stmt = stmt.limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_messenger_chat_id(
        self,
        messenger: str,
        chat_id: str,
        max_attempts: int = 3
    ) -> list[InboxORM]:
        """Получить сообщения чата."""
        stmt = select(InboxORM).where(
            InboxORM.messenger == messenger,
            InboxORM.chat_id == chat_id,
            self._filter_pending(max_attempts)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def mark_success(self, ids: list[int]) -> None:
        """Отметить успешно обработанное сообщение."""
        stmt = update(InboxORM).where(
            InboxORM.id.in_(ids)
        ).values(
            processed_at=func.now(),
            status=EventStatus.SUCCESS,
            attempts=InboxORM.attempts + 1
        )
        await self._session.execute(stmt)

    async def mark_failed(self, ids: list[int], reason: str | None = None) -> None:
        """Отметить неуспешно обработанные сообщения."""
        stmt = update(InboxORM).where(
            InboxORM.id.in_(ids)
        ).values(
            processed_at=func.now(),
            status=EventStatus.FAILED,
            attempts=InboxORM.attempts + 1,
            reason=reason
        )
        await self._session.execute(stmt)


if __name__ == '__main__':
    import asyncio

    from src.dependencies import container


    async def main():
        from src.uow import UnitOfWork
        async with container() as c:
            uow = await c.get(UnitOfWork)
            async with uow:
                a = await uow.inbox.get_for_processing_by_chat('telegram', 10)
                print(a)


    asyncio.run(main())
