from sqlalchemy import insert, select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import OutboxORM


class OutboxRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        messenger: str,
        payload: dict
    ):
        stmt = insert(OutboxORM).values(
            messenger=messenger,
            payload=payload
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def get_one_pending(self, messenger: str, max_attempts: int = 3) -> OutboxORM | None:
        stmt = select(OutboxORM).where(
            OutboxORM.messenger == messenger,
            OutboxORM.processed_at.is_(None),
            OutboxORM.attempts < max_attempts
        ).with_for_update(skip_locked=True).order_by(OutboxORM.created_at).limit(1)
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def mark_success(self, _id: int) -> None:
        stmt = update(OutboxORM).where(OutboxORM.id == _id).values(
            processed_at=func.now(),
            attempts=OutboxORM.attempts + 1
        )
        await self._session.execute(stmt)

    async def mark_failed(self, _id: int, reason: str) -> None:
        stmt = update(OutboxORM).where(OutboxORM.id == _id).values(
            attempts=OutboxORM.attempts + 1,
            reason=reason
        )
        await self._session.execute(stmt)
