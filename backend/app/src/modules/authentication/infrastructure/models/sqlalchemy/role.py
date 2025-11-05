from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin

from ...database import AuthenticationBase

if TYPE_CHECKING:
    from .role_permission import RolePermission
    from .user import User


class Role(AuthenticationBase, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(
        back_populates="roles", secondary="user_roles", passive_deletes=True
    )
    permission_links: Mapped[list["RolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )

    __table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
