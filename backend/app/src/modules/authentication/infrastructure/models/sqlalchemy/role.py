from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin

if TYPE_CHECKING:
    from .plant import Plant
    from .role_document import RoleDocument
    from .role_permission import RolePermission
    from .role_scada import RoleScada
    from .user import User


class Role(Base, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(
        back_populates="roles", secondary="user_roles", passive_deletes=True
    )
    plants: Mapped[list["Plant"]] = relationship(
        back_populates="roles", secondary="role_plants", passive_deletes=True
    )
    permission_links: Mapped[list["RolePermission"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )
    document_links: Mapped[list["RoleDocument"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, single_parent=True
    )
    scada_links: Mapped[list["RoleScada"]] = relationship(
        back_populates="role",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    __table_args__ = (UniqueConstraint("name", "created_by_id", name="uq_role_name_created_by_id"),)