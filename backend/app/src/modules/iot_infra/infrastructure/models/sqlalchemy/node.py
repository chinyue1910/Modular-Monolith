from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin, OperationMixin

if TYPE_CHECKING:
    from .plant import Plant
    from .tag import Tag


class Node(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None]

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="nodes")

    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("nodes.id", ondelete="SET NULL"))
    parent: Mapped["Node | None"] = relationship(remote_side=[id], back_populates="children")
    children: Mapped[list["Node"]] = relationship(back_populates="parent")

    tags: Mapped[list["Tag"]] = relationship(
        back_populates="nodes", secondary="node_tags", passive_deletes=True
    )

    __local_table_args__ = (UniqueConstraint("name", "plant_id", name="uq_node_name_plant_id"),)

    @property
    def plant_name(self) -> str | None:
        return self.plant.name if self.plant else None
