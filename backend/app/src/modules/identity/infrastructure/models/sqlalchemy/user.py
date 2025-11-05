from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from ....domain.value_objects import AlarmLevel
from ...database import IdentityBase
from .user_role import UserRole


if TYPE_CHECKING:
    from .role import Role


class User(IdentityBase, TimestampMixin, SoftDeleteMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None]
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    alarm_level: Mapped[AlarmLevel | None] = mapped_column(Enum(AlarmLevel, schema="identity"), default=None)

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary=UserRole.__table__, passive_deletes=True
    )

    children: Mapped[list["User"]] = relationship(foreign_keys="User.created_by_id", join_depth=1)
    role_children: Mapped[list["Role"]] = relationship(foreign_keys="Role.created_by_id")

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
