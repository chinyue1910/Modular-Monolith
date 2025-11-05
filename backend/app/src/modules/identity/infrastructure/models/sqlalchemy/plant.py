from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base
from .role_plant import IdentityRolePlant

if TYPE_CHECKING:
    from .role import IdentityRole


class IdentityPlant(Base):
    __tablename__ = "plants"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["IdentityRole"]] = relationship(
        back_populates="plants", secondary=IdentityRolePlant.__table__
    )
