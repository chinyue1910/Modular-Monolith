from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User
    from src.modules.work_order.infrastructure.models.sqlalchemy import (
        MaintenanceRule,
        WorkOrder,
        MaintenanceRuleException,
        WorkOrderInstantCache,
    )

    from .plant import Plant
    from .sensor_tag import SensorTag


class Node(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    device_type: Mapped[str | None] = mapped_column(nullable=True)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="nodes")

    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("nodes.id", ondelete="SET NULL"))
    parent: Mapped["Node | None"] = relationship(remote_side=[id], back_populates="children")
    children: Mapped[list["Node"]] = relationship(back_populates="parent")

    sensor_tags: Mapped[list["SensorTag"]] = relationship(back_populates="device")
    maintenance_rules: Mapped[list["MaintenanceRule"]] = relationship(back_populates="device")
    work_orders: Mapped[list["WorkOrder"]] = relationship(back_populates="device")
    maintenance_rule_exceptions: Mapped[list["MaintenanceRuleException"]] = relationship(
        back_populates="device"
    )
    instant_caches: Mapped[list["WorkOrderInstantCache"]] = relationship(back_populates="device")

    created_by: Mapped["User | None"] = relationship(foreign_keys="Node.created_by_id")

    __table_args__: tuple[UniqueConstraint] = (
        UniqueConstraint("name", "plant_id", name="uq_node_name_plant_id"),
    )

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None

    @property
    def is_device(self) -> bool:
        return self.device_type is not None

    @property
    def is_group(self) -> bool:
        return self.device_type is None
