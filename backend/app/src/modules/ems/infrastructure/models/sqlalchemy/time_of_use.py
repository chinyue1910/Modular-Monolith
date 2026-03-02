from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base, TimestampMixin


class TimeOfUse(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(nullable=False)
    currency: Mapped[str] = mapped_column(nullable=False)
    start_date: Mapped[date] = mapped_column(nullable=False)
    summer_start: Mapped[date] = mapped_column(nullable=False)
    summer_end: Mapped[date] = mapped_column(nullable=False)
    config: Mapped[Any] = mapped_column(JSONB, nullable=False)
