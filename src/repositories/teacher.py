from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.teacher import Teacher
from src.models import TeacherORM


class TeacherRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_all(self, for_booking: bool = False) -> list[Teacher]:
        stmt = select(TeacherORM)
        if for_booking:
            stmt = stmt.where(TeacherORM.is_booking_available.is_(True))
        result = await self._session.execute(
            stmt
        )
        return [_construct(r) for r in result.scalars().all()]

    async def get_id_mapper(self, for_booking: bool = False) -> dict[int, str]:
        teachers = await self.get_all(for_booking=for_booking)
        return {t.id: t.full_name for t in teachers}

    async def get_by_id(self, _id: int):
        return await self._session.get(TeacherORM, _id)


def _construct(teacher: TeacherORM) -> Teacher:
    return Teacher(
        id=teacher.id,
        name=teacher.name,
        surname=teacher.surname
    )
