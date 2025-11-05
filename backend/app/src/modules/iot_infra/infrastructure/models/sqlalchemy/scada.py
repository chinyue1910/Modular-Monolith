from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from .plant import IotInfraPlant
    from .user import IotInfraUser


class IotInfraScada(Base, TimestampMixin, OperationMixin):
    __tablename__ = "scadas"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)
    json_setting: Mapped[Any | None] = mapped_column(JSON)
    page: Mapped[str] = mapped_column(nullable=False)
    path: Mapped[str] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["IotInfraPlant"] = relationship(back_populates="scadas")

    created_by: Mapped["IotInfraUser"] = relationship(foreign_keys="IotInfraScada.created_by_id")

    __local_table_args__ = (UniqueConstraint("name", "plant_id", name="uq_scada_name_plant_id"),)

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
