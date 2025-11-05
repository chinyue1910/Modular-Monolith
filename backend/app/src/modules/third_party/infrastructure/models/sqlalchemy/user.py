from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...database import ThirdPartyBase
from .user_role import UserRole

if TYPE_CHECKING:
    from .role import Role


class User(ThirdPartyBase):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str]
    password: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    verified_at: Mapped[datetime | None]

    roles: Mapped[list["Role"]] = relationship(
        back_populates="users", secondary=UserRole.__table__, passive_deletes=True
    )

    @property
    def active_roles(self) -> list["Role"]:
        return [role for role in self.roles if role.active]
