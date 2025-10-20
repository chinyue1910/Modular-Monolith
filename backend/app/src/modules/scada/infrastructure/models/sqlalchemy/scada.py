from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.authentication.infrastructure.models import RoleScada
    from src.modules.iot_infra.infrastructure.models import Plant


class Scada(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)
    json_setting: Mapped[Any | None] = mapped_column(JSON)
    page: Mapped[str | None] = mapped_column(nullable=True)
    path: Mapped[str | None] = mapped_column(nullable=True)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="scadas")

    role_links: Mapped[list["RoleScada"]] = relationship(
        back_populates="scada",
        cascade="all, delete-orphan",
        single_parent=True,
        passive_deletes=True,
    )

    __table_args__ = (UniqueConstraint("name", "plant_id", name="uq_scada_name_plant_id"),)
