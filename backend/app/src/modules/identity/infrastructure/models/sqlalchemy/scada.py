from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

from .role_scada import IdentityRoleScada

if TYPE_CHECKING:
    from .plant import IdentityPlant
    from .role import IdentityRole


class IdentityScada(Base):
    __tablename__ = "scadas"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["IdentityRole"]] = relationship(
        back_populates="scadas", secondary=IdentityRoleScada.__table__, passive_deletes=True
    )

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["IdentityPlant"] = relationship(back_populates="scadas")
