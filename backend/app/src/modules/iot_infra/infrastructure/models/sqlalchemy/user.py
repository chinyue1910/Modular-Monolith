from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin

from ...database import IotInfraBase
from .user_role import UserRole

if TYPE_CHECKING:
    from .role import Role


class User(IotInfraBase, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary=UserRole.__table__, passive_deletes=True
    )

    children: Mapped[list["User"]] = relationship(
        foreign_keys="User.created_by_id", join_depth=1
    )
    role_children: Mapped[list["Role"]] = relationship(
        foreign_keys="Role.created_by_id"
    )

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
