from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import TimestampMixin, OperationMixin

from ...database import IotInfraBase
from .node_tag import NodeTag

if TYPE_CHECKING:
    from .plant import Plant
    from .tag import Tag
    from .user import User


class Node(IotInfraBase, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None]

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="nodes")

    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("nodes.id", ondelete="SET NULL"))
    parent: Mapped["Node | None"] = relationship(
        remote_side=[id], back_populates="children"
    )
    children: Mapped[list["Node"]] = relationship(back_populates="parent")

    tags: Mapped[list["Tag"]] = relationship(
        back_populates="nodes", secondary=NodeTag.__table__, passive_deletes=True
    )

    created_by: Mapped["User"] = relationship(foreign_keys="Node.created_by_id")

    __table_args__ = (UniqueConstraint("name", "plant_id", name="uq_node_name_plant_id"),)

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
