from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from ....domain.value_objects import AlarmLevel
from .user_role import IdentityUserRole


if TYPE_CHECKING:
    from .role import IdentityRole


class IdentityUser(Base, TimestampMixin, SoftDeleteMixin, OperationMixin):
    __tablename__ = "users"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str | None]
    email: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    alarm_level: Mapped[AlarmLevel | None] = mapped_column(Enum(AlarmLevel), default=None)

    roles: Mapped[list["IdentityRole"]] = relationship(
        back_populates="users", secondary=IdentityUserRole.__table__, passive_deletes=True
    )

    children: Mapped[list["IdentityUser"]] = relationship(
        "IdentityUser", foreign_keys="[IdentityUser.created_by_id]", back_populates="created_by", join_depth=1
    )
    role_children: Mapped[list["IdentityRole"]] = relationship(
        "IdentityRole", foreign_keys="[IdentityRole.created_by_id]", back_populates="created_by"
    )

    @property
    def active_roles(self) -> list["IdentityRole"]:
        return [role for role in self.roles if role.active]
