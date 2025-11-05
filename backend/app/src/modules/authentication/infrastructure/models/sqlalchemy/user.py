from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from .user_role import AuthenticationUserRole

if TYPE_CHECKING:
    from .role import AuthenticationRole


class AuthenticationUser(
    Base, TimestampMixin, SoftDeleteMixin, OperationMixin["AuthenticationUser"]
):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None]
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    verified_at: Mapped[datetime | None]

    roles: Mapped[list["AuthenticationRole"]] = relationship(
        back_populates="users", secondary=AuthenticationUserRole.__table__, passive_deletes=True
    )

    children: Mapped[list["AuthenticationUser"]] = relationship(
        foreign_keys="[AuthenticationUser.created_by_id]",
        back_populates="created_by",
        join_depth=1,
    )
    role_children: Mapped[list["AuthenticationRole"]] = relationship(
        "AuthenticationRole",
        foreign_keys="[AuthenticationRole.created_by_id]",
        back_populates="created_by",
    )

    @property
    def active_roles(self) -> list["AuthenticationRole"]:
        return [role for role in self.roles if role.active]
