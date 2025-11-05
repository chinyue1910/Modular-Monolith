from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class RolePermission(Base):
    name: Mapped[str] = mapped_column(nullable=False)

    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))

    __local_table_args__ = (
        PrimaryKeyConstraint("role_id", "name", name="uq_role_permission"),
    )
