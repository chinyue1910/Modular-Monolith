from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

from .user_role import IotInfraUserRole
from .role_plant import IotInfraRolePlant
from .role_scada import IotInfraRoleScada


if TYPE_CHECKING:
    from .plant import IotInfraPlant
    from .role_permission import IotInfraRolePermission
    from .scada import IotInfraScada
    from .user import IotInfraUser


class IotInfraRole(Base, OperationMixin):
    __tablename__ = "roles"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["IotInfraUser"]] = relationship(
        back_populates="roles", secondary=IotInfraUserRole.__table__, passive_deletes=True
    )
    plants: Mapped[list["IotInfraPlant"]] = relationship(
        back_populates="roles", secondary=IotInfraRolePlant.__table__, passive_deletes=True
    )
    scadas: Mapped[list["IotInfraScada"]] = relationship(
        back_populates="roles", secondary=IotInfraRoleScada.__table__, passive_deletes=True
    )
    permission_links: Mapped[list["IotInfraRolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )

    __local_table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
