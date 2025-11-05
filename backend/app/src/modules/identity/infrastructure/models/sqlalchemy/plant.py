from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...database import IdentityBase
from .role_plant import RolePlant

if TYPE_CHECKING:
    from .role import Role


class Plant(IdentityBase):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["Role"]] = relationship(
        back_populates="plants", secondary=RolePlant.__table__
    )
