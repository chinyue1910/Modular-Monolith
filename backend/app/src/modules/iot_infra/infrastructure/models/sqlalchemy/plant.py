from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

if TYPE_CHECKING:
    from src.modules.alarm.infrastructure.models import AlarmNotification, AlertRule
    from src.modules.ems.infrastructure.models import ContractedDemand
    from src.modules.identity.infrastructure.models import Role, User
    from src.modules.notification.infrastructure.models import LineBot
    from src.modules.work_order.infrastructure.models import WorkOrderNotification

    from .device import Device
    from .emission_factor import EmissionFactor
    from .gateway import Gateway
    from .node import Node
    from .scada import Scada
    from .sensor_tag import SensorTag


class Plant(Base, SoftDeleteMixin, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    plant_uid: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    country: Mapped[str | None] = mapped_column(nullable=True)
    state: Mapped[str | None] = mapped_column(nullable=True)
    city: Mapped[str | None] = mapped_column(nullable=True)
    address: Mapped[str | None] = mapped_column(nullable=True)
    longitude: Mapped[float | None] = mapped_column(nullable=True)
    latitude: Mapped[float | None] = mapped_column(nullable=True)

    roles: Mapped[list["Role"]] = relationship(back_populates="plants", secondary="role_plants")
    nodes: Mapped[list["Node"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )
    devices: Mapped[list["Device"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )
    scadas: Mapped[list["Scada"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )
    gateways: Mapped[list["Gateway"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )
    sensor_tags: Mapped[list["SensorTag"]] = relationship(
        back_populates="plant", primaryjoin="SensorTag.plant_uid == Plant.plant_uid"
    )
    line_bots: Mapped[list["LineBot"]] = relationship(
        back_populates="plants", secondary="plant_line_bots"
    )
    work_order_notifications: Mapped[list["WorkOrderNotification"]] = relationship(
        back_populates="plant"
    )
    alarm_notifications: Mapped[list["AlarmNotification"]] = relationship(back_populates="plant")
    alert_rules: Mapped[list["AlertRule"]] = relationship(back_populates="plant")
    contracted_demands: Mapped[list["ContractedDemand"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )
    emission_factors: Mapped[list["EmissionFactor"]] = relationship(
        back_populates="plant", cascade="all, delete-orphan", passive_deletes=True
    )

    created_by: Mapped["User | None"] = relationship(foreign_keys="Plant.created_by_id")

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
