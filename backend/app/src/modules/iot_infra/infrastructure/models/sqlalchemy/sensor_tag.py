from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Computed, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin, TimestampMixin

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .gateway import Gateway
    from .device import Device
    from .plant import Plant


class SensorTag(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    data_type: Mapped[str | None] = mapped_column(nullable=True)
    topic: Mapped[str] = mapped_column(nullable=False)
    control: Mapped[bool | None] = mapped_column(nullable=True)

    plant_uid: Mapped[str] = mapped_column(
        ForeignKey("plants.plant_uid"), Computed("split_part(topic, '/', 1)", persisted=True)
    )

    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    device: Mapped["Device"] = relationship(back_populates="sensor_tags")

    gateway_id: Mapped[UUID] = mapped_column(ForeignKey("gateways.id", ondelete="CASCADE"))
    gateway: Mapped["Gateway"] = relationship(back_populates="sensor_tags")

    plant: Mapped["Plant"] = relationship(
        back_populates="sensor_tags", primaryjoin="SensorTag.plant_uid == Plant.plant_uid"
    )

    @property
    def gateway_name(self) -> str | None:
        return self.gateway.name if self.gateway else None

    @property
    def plant_name(self) -> str:
        return self.plant.name
