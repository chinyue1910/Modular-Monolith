from typing import Any
from uuid import UUID
from datetime import date
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin


class TimeOfUse(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(nullable=False)
    currency: Mapped[str] = mapped_column(nullable=False)
    start_date: Mapped[date] = mapped_column(nullable=False)
    summer_start: Mapped[date] = mapped_column(nullable=False)
    summer_end: Mapped[date] = mapped_column(nullable=False)
    config: Mapped[Any] = mapped_column(JSON, nullable=False)
