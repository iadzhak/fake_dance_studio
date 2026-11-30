from datetime import datetime

from sqlalchemy import String, DateTime, func, SmallInteger, text, BigInteger, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from src.core.db import Base


class OutboxORM(Base):
    __tablename__ = 'outbox'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    messenger: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    attempts: Mapped[int] = mapped_column(SmallInteger, server_default=text('0'), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(250), nullable=True)

    __table_args__ = (
        Index(
            'idx_outbox_unprocessed',
            'messenger',
            postgresql_where=text('processed_at IS NULL'),
        ),
    )
