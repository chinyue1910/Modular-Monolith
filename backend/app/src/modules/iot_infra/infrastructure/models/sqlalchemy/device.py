from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.domain.value_objects import DeviceTypeEnum
from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User

    from .plant import Plant
    from .node import Node
    from .sensor_tag import SensorTag


class Device(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    device_type: Mapped[DeviceTypeEnum] = mapped_column(Enum(DeviceTypeEnum), nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="devices")

    node_id: Mapped[UUID | None] = mapped_column(ForeignKey("nodes.id", ondelete="SET NULL"))
    node: Mapped["Node | None"] = relationship(back_populates="devices")

    sensor_tags: Mapped[list["SensorTag"]] = relationship(back_populates="device")

    created_by: Mapped["User | None"] = relationship(foreign_keys="Device.created_by_id")

    __table_args__: tuple[UniqueConstraint] = (
        UniqueConstraint("name", "plant_id", name="uq_device_name_plant_id"),
    )

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
