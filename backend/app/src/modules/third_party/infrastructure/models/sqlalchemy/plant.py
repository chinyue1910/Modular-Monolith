from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...database import ThirdPartyBase
from .role_plant import RolePlant
from .plant_line_bot import PlantLineBot

if TYPE_CHECKING:
    from .line_bot import LineBot
    from .role import Role


class Plant(ThirdPartyBase):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]

    roles: Mapped[list["Role"]] = relationship(
        back_populates="plants", secondary=RolePlant.__table__
    )

    line_bots: Mapped[list["LineBot"]] = relationship(
        back_populates="plants", secondary=PlantLineBot.__table__
    )
