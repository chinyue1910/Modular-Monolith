from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

if TYPE_CHECKING:
    from .user import AuthenticationUser


class AuthenticationRole(Base, OperationMixin["AuthenticationUser"]):
    from .role_permission import AuthenticationRolePermission
    from .user import AuthenticationUser
    from .user_role import AuthenticationUserRole

    __tablename__ = "roles"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["AuthenticationUser"]] = relationship(
        back_populates="roles", secondary=AuthenticationUserRole.__table__, passive_deletes=True
    )
    permission_links: Mapped[list["AuthenticationRolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )

    __local_table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
