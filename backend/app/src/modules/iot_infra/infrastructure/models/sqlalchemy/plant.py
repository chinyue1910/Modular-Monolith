from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from .role_plant import IotInfraRolePlant

if TYPE_CHECKING:
    from .gateway import IotInfraGateway
    from .node import IotInfraNode
    from .role import IotInfraRole
    from .scada import IotInfraScada
    from .tag import IotInfraTag
    from .user import IotInfraUser


class IotInfraPlant(Base, SoftDeleteMixin, TimestampMixin, OperationMixin):
    __tablename__ = "plants"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    plant_uid: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    country: Mapped[str | None]
    state: Mapped[str | None]
    city: Mapped[str | None]
    address: Mapped[str | None]
    longitude: Mapped[float | None]
    latitude: Mapped[float | None]
    remark: Mapped[str | None]

    roles: Mapped[list["IotInfraRole"]] = relationship(
        back_populates="plants", secondary=IotInfraRolePlant.__table__
    )
    nodes: Mapped[list["IotInfraNode"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    scadas: Mapped[list["IotInfraScada"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    gateways: Mapped[list["IotInfraGateway"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    tags: Mapped[list["IotInfraTag"]] = relationship(
        back_populates="plant", primaryjoin="Tag.plant_uid == Plant.plant_uid"
    )

    created_by: Mapped["IotInfraUser"] = relationship(foreign_keys="IotInfraPlant.created_by_id")

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
