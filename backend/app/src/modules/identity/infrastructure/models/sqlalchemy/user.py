from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from ....domain.value_objects import AlarmLevel

if TYPE_CHECKING:
    from src.modules.third_party.infrastructure.models import LineAccount

    from .role import Role


class User(Base, TimestampMixin, SoftDeleteMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None]
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    alarm_level: Mapped[AlarmLevel | None] = mapped_column(Enum(AlarmLevel), default=None)
    verified_at: Mapped[datetime | None]

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary="user_roles", passive_deletes=True
    )

    line_accounts: Mapped[list["LineAccount"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    children: Mapped[list["User"]] = relationship(foreign_keys="User.created_by_id", join_depth=1)

    role_children: Mapped[list["Role"]] = relationship(foreign_keys="Role.created_by_id")

    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
