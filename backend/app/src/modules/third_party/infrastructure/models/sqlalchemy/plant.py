from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base

from .role_plant import ThirdPartyRolePlant
from .plant_line_bot import ThirdPartyPlantLineBot

if TYPE_CHECKING:
    from .line_bot import ThirdPartyLineBot
    from .role import ThirdPartyRole


class ThirdPartyPlant(Base):
    __tablename__ = "plants"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]

    roles: Mapped[list["ThirdPartyRole"]] = relationship(
        back_populates="plants", secondary=ThirdPartyRolePlant.__table__
    )

    line_bots: Mapped[list["ThirdPartyLineBot"]] = relationship(
        back_populates="plants", secondary=ThirdPartyPlantLineBot.__table__
    )
