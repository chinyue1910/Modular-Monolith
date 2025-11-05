from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import OperationMixin

from ...database import ThirdPartyBase
from .role_plant import RolePlant
from .user_role import UserRole

if TYPE_CHECKING:
    from .plant import Plant
    from .user import User


class Role(ThirdPartyBase, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(
        back_populates="roles", secondary=UserRole.__table__, passive_deletes=True
    )
    plants: Mapped[list["Plant"]] = relationship(
        back_populates="roles", secondary=RolePlant.__table__, passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
