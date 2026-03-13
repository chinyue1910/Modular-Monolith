from typing import Any, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin

if TYPE_CHECKING:
    from .time_of_use import TimeOfUse


class Tariff(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    config: Mapped[Any] = mapped_column(JSONB, nullable=False)

    time_of_use_id: Mapped[UUID] = mapped_column(ForeignKey("time_of_uses.id"), nullable=False)
    time_of_use: Mapped["TimeOfUse"] = relationship(back_populates="tariffs")
