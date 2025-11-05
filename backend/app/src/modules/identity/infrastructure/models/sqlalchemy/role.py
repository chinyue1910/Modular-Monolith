from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

from .user_role import IdentityUserRole
from .role_plant import IdentityRolePlant
from .role_scada import IdentityRoleScada


if TYPE_CHECKING:
    from .plant import IdentityPlant
    from .role_permission import IdentityRolePermission
    from .scada import IdentityScada
    from .user import IdentityUser


class IdentityRole(Base, OperationMixin):
    __tablename__ = "roles"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["IdentityUser"]] = relationship(
        back_populates="roles", secondary=IdentityUserRole.__table__, passive_deletes=True
    )
    plants: Mapped[list["IdentityPlant"]] = relationship(
        back_populates="roles", secondary=IdentityRolePlant.__table__, passive_deletes=True
    )
    scadas: Mapped[list["IdentityScada"]] = relationship(
        back_populates="roles", secondary=IdentityRoleScada.__table__, passive_deletes=True
    )
    permission_links: Mapped[list["IdentityRolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )

    __local_table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
