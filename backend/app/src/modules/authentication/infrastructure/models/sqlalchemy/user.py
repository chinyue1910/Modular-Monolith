from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

import pyotp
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
    from .role import Role
    from .tenant import Tenant


class User(Base, TimestampMixin, SoftDeleteMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None]
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(default=pyotp.random_base32)
    verified_at: Mapped[datetime | None]
    alarm_level: Mapped[AlarmLevel | None] = mapped_column(Enum(AlarmLevel))

    tenant_id: Mapped[UUID | None] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
    tenant: Mapped["Tenant"] = relationship(back_populates="users")

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary="user_roles", passive_deletes=True
    )

    children: Mapped[list["User"]] = relationship(
        "User", foreign_keys="[User.created_by_id]", back_populates="created_by", join_depth=1
    )
    role_children: Mapped[list["Role"]] = relationship(
        "Role", foreign_keys="[Role.created_by_id]", back_populates="created_by"
    )

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
