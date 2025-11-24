from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User

    from .plant import Plant
    from .sensor_tag import SensorTag
    from .node import Node


class Device(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    device_type: Mapped[str] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="devices")

    nodes: Mapped[list["Node"]] = relationship(
        back_populates="devices", secondary="node_devices", passive_deletes=True
    )

    sensor_tags: Mapped[list["SensorTag"]] = relationship(back_populates="device")

    created_by: Mapped["User | None"] = relationship(foreign_keys="Device.created_by_id")

    __table_args__ = (UniqueConstraint("name", "plant_id", name="uq_device_name_plant_id"),)

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
