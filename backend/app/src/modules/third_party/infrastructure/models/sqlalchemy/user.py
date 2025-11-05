from typing import TYPE_CHECKING
from uuid import UUID
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base

from .user_role import ThirdPartyUserRole

if TYPE_CHECKING:
    from .role import ThirdPartyRole


class ThirdPartyUser(Base):
    __tablename__ = "users"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str]
    password: Mapped[str] = mapped_column(nullable=False)
    two_factor: Mapped[str] = mapped_column(nullable=False)
    verified_at: Mapped[datetime | None]

    roles: Mapped[list["ThirdPartyRole"]] = relationship(
        back_populates="users", secondary=ThirdPartyUserRole.__table__, passive_deletes=True
    )

    @property
    def active_roles(self) -> list["ThirdPartyRole"]:
        return [role for role in self.roles if role.active]
