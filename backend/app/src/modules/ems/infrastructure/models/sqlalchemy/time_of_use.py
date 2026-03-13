from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin

if TYPE_CHECKING:
    from .tariff import Tariff


class TimeOfUse(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(nullable=False, unique=True)
    currency: Mapped[str] = mapped_column(nullable=False)
    start_date: Mapped[date] = mapped_column(nullable=False)
    summer_start: Mapped[str] = mapped_column(nullable=False)
    summer_end: Mapped[str] = mapped_column(nullable=False)

    tariffs: Mapped[list["Tariff"]] = relationship(back_populates="time_of_use")
