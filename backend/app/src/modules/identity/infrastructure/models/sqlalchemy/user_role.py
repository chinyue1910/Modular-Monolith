from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class UserRole(Base):
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))

    __local_table_args__ = (PrimaryKeyConstraint("user_id", "role_id", name="uq_user_role"),)
