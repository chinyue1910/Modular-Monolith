from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

from .user_role import IotInfraUserRole

if TYPE_CHECKING:
    from .role import IotInfraRole


class IotInfraUser(Base, OperationMixin):
    __tablename__ = "users"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["IotInfraRole"]] = relationship(
        back_populates="users", secondary=IotInfraUserRole.__table__, passive_deletes=True
    )

    children: Mapped[list["IotInfraUser"]] = relationship(
        "IotInfraUser",
        foreign_keys="[IotInfraUser.created_by_id]",
        back_populates="created_by",
        join_depth=1,
    )
    role_children: Mapped[list["IotInfraRole"]] = relationship(
        "IotInfraRole", foreign_keys="[IotInfraRole.created_by_id]", back_populates="created_by"
    )

    @property
    def active_roles(self) -> list["IotInfraRole"]:
        return [role for role in self.roles if role.active]
