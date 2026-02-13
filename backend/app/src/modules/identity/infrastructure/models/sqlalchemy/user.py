from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.modules.alarm.domain.value_objects import AlertSeverity
from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

if TYPE_CHECKING:
    from src.modules.notification.infrastructure.models import LineAccount

    from .role import Role


class User(Base, TimestampMixin, SoftDeleteMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None] = mapped_column()
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    alert_severity: Mapped[AlertSeverity | None] = mapped_column(Enum(AlertSeverity), default=None)
    verified_at: Mapped[datetime | None] = mapped_column()

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary="user_roles", passive_deletes=True
    )

    line_accounts: Mapped[list["LineAccount"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    children: Mapped[list["User"]] = relationship(foreign_keys="User.created_by_id", join_depth=1)

    role_children: Mapped[list["Role"]] = relationship(foreign_keys="Role.created_by_id")

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
