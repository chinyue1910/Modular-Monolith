from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import OperationMixin

from ...database import IotInfraBase
from .user_role import UserRole
from .role_plant import RolePlant
from .role_scada import RoleScada


if TYPE_CHECKING:
    from .plant import Plant
    from .role_permission import RolePermission
    from .scada import Scada
    from .user import User


class Role(IotInfraBase, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(
        back_populates="roles", secondary=UserRole.__table__, passive_deletes=True
    )
    plants: Mapped[list["Plant"]] = relationship(
        back_populates="roles", secondary=RolePlant.__table__, passive_deletes=True
    )
    scadas: Mapped[list["Scada"]] = relationship(
        back_populates="roles", secondary=RoleScada.__table__, passive_deletes=True
    )
    permission_links: Mapped[list["RolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )

    __table_args__ = (
        UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),
    )
