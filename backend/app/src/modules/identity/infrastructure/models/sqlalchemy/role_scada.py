from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class RoleScada(Base):
    scada_id: Mapped[UUID] = mapped_column(ForeignKey("scadas.id", ondelete="CASCADE"))
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))

    __local_table_args__ = (PrimaryKeyConstraint("role_id", "scada_id", name="uq_role_scada"),)
