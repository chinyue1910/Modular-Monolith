from typing import TYPE_CHECKING
from uuid import UUID
from datetime import datetime
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import TimestampMixin

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .plant import Plant
    from .sensor_tag import SensorTag


class Gateway(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    vendor: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(nullable=True)
    client_id: Mapped[str] = mapped_column(nullable=False)
    connection_status_updated_at: Mapped[datetime | None] = mapped_column(nullable=True)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="gateways")

    sensor_tags: Mapped[list["SensorTag"]] = relationship(
        back_populates="gateway", cascade="all, delete-orphan"
    )
