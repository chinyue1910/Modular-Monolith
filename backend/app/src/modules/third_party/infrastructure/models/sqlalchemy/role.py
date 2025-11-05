from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

from .user_role import ThirdPartyUserRole
from .role_plant import ThirdPartyRolePlant


if TYPE_CHECKING:
    from .plant import ThirdPartyPlant
    from .user import ThirdPartyUser


class ThirdPartyRole(Base, OperationMixin):
    __tablename__ = "roles"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["ThirdPartyUser"]] = relationship(
        back_populates="roles", secondary=ThirdPartyUserRole.__table__, passive_deletes=True
    )
    plants: Mapped[list["ThirdPartyPlant"]] = relationship(
        back_populates="roles", secondary=ThirdPartyRolePlant.__table__, passive_deletes=True
    )

    __local_table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
