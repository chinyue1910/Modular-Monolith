from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import Role, User

    from .plant import Plant


class Scada(Base, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)
    json_setting: Mapped[Any | None] = mapped_column(JSONB)
    page: Mapped[str] = mapped_column(nullable=False)
    path: Mapped[str] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="scadas")

    roles: Mapped[list["Role"]] = relationship(
        back_populates="scadas", secondary="role_scadas", passive_deletes=True
    )

    created_by: Mapped["User | None"] = relationship(foreign_keys="Scada.created_by_id")

    __table_args__: tuple[UniqueConstraint] = (
        UniqueConstraint("name", "plant_id", name="uq_scada_name_plant_id"),
    )

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
