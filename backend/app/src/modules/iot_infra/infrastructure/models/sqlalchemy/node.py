from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin, OperationMixin

from .node_tag import IotInfraNodeTag

if TYPE_CHECKING:
    from .plant import IotInfraPlant
    from .tag import IotInfraTag
    from .user import IotInfraUser


class IotInfraNode(Base, TimestampMixin, OperationMixin):
    __tablename__ = "nodes"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None]

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["IotInfraPlant"] = relationship(back_populates="nodes")

    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("nodes.id", ondelete="SET NULL"))
    parent: Mapped["IotInfraNode | None"] = relationship(
        remote_side=[id], back_populates="children"
    )
    children: Mapped[list["IotInfraNode"]] = relationship(back_populates="parent")

    tags: Mapped[list["IotInfraTag"]] = relationship(
        back_populates="nodes", secondary=IotInfraNodeTag.__table__, passive_deletes=True
    )

    created_by: Mapped["IotInfraUser"] = relationship(foreign_keys="IotInfraNode.created_by_id")

    __local_table_args__ = (UniqueConstraint("name", "plant_id", name="uq_node_name_plant_id"),)

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
