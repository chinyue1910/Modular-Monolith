from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Computed, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin, TimestampMixin

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .gateway import Gateway
    from .node import Node
    from .plant import Plant

    from src.modules.identity.infrastructure.models import User


class Tag(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    topic: Mapped[str] = mapped_column(nullable=False)
    control: Mapped[bool] = mapped_column(nullable=False)
    remark: Mapped[str | None]

    plant_uid: Mapped[str] = mapped_column(
        ForeignKey("plants.plant_uid"), Computed("split_part(topic, '/', 1)", persisted=True)
    )
    tag_uid: Mapped[str] = mapped_column(
        Computed("split_part(topic, '/', 2)", persisted=True), unique=True
    )

    nodes: Mapped[list["Node"]] = relationship(
        back_populates="tags", secondary="node_tags", passive_deletes=True
    )

    gateway_id: Mapped[UUID | None] = mapped_column(ForeignKey("gateways.id", ondelete="SET NULL"))
    gateway: Mapped["Gateway"] = relationship(back_populates="tags")

    plant: Mapped["Plant"] = relationship(
        back_populates="tags", primaryjoin="Tag.plant_uid == Plant.plant_uid"
    )

    @property
    def gateway_name(self) -> str | None:
        return self.gateway.name if self.gateway else None

    @property
    def plant_name(self) -> str:
        return self.plant.name
