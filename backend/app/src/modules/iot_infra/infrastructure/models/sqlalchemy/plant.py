from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin, SoftDeleteMixin, TimestampMixin

from ...database import IotInfraBase
from .role_plant import RolePlant

if TYPE_CHECKING:
    from .gateway import Gateway
    from .node import Node
    from .role import Role
    from .scada import Scada
    from .tag import Tag
    from .user import User


class Plant(IotInfraBase, SoftDeleteMixin, TimestampMixin, OperationMixin):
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

    roles: Mapped[list["Role"]] = relationship(
        back_populates="plants", secondary=RolePlant.__table__
    )
    nodes: Mapped[list["Node"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    scadas: Mapped[list["Scada"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    gateways: Mapped[list["Gateway"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    tags: Mapped[list["Tag"]] = relationship(
        back_populates="plant", primaryjoin="Tag.plant_uid == Plant.plant_uid"
    )

    created_by: Mapped["User"] = relationship(foreign_keys="Plant.created_by_id")

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
