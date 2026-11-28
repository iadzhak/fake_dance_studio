from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from starlette.requests import Request

from src.core.db import Base


class TeacherORM(Base):
    __tablename__ = 'teachers'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    surname: Mapped[str] = mapped_column(String(50), nullable=False)

    def __admin_repr__(self, request: Request) -> str:
        return f'{self.name} {self.surname}'
