from sqlalchemy import String, LargeBinary
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base


class ConfigORM(Base):
    __tablename__ = 'configs'

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    blob: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
