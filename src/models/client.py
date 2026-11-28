from sqlalchemy import Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base


class ClientORM(Base):
    __tablename__ = 'clients'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=True)
    surname: Mapped[str] = mapped_column(String(50), nullable=True)
    phone: Mapped[str] = mapped_column(String(25), nullable=True, unique=True)
    tg_username: Mapped[str] = mapped_column(String(50), nullable=True, unique=True)
    ai_response: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
