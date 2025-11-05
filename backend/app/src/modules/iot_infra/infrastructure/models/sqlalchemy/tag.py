from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Computed, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

from .node_tag import IotInfraNodeTag

if TYPE_CHECKING:
    from .gateway import IotInfraGateway
    from .node import IotInfraNode
    from .plant import IotInfraPlant


class IotInfraTag(Base, TimestampMixin, OperationMixin):
    __tablename__ = "tags"
    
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

    nodes: Mapped[list["IotInfraNode"]] = relationship(
        back_populates="tags", secondary=IotInfraNodeTag.__table__, passive_deletes=True
    )

    gateway_id: Mapped[UUID | None] = mapped_column(ForeignKey("gateways.id", ondelete="SET NULL"))
    gateway: Mapped["IotInfraGateway"] = relationship(back_populates="tags")

    plant: Mapped["IotInfraPlant"] = relationship(
        back_populates="tags", primaryjoin="Tag.plant_uid == Plant.plant_uid"
    )

    @property
    def gateway_name(self) -> str | None:
        return self.gateway.name if self.gateway else None

    @property
    def plant_name(self) -> str:
        return self.plant.name
