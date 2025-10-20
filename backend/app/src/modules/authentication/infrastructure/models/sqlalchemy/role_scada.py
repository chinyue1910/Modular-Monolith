from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.modules.shared.domain.value_objects import ScadaPermission
from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .role import Role
    from .scada import Scada


class RoleScada(Base):
    local: Mapped[ScadaPermission] = mapped_column(Enum(ScadaPermission), nullable=False)
    remote: Mapped[ScadaPermission] = mapped_column(Enum(ScadaPermission), nullable=False)

    scada_id: Mapped[UUID] = mapped_column(ForeignKey("scadas.id", ondelete="CASCADE"))
    scada: Mapped["Scada"] = relationship(back_populates="role_links")

    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))
    role: Mapped["Role"] = relationship(back_populates="scada_links")

    __table_args__ = (PrimaryKeyConstraint("role_id", "scada_id", name="uq_role_scada"),)
