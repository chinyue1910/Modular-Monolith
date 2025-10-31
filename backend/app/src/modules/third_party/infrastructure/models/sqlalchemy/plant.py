from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .line_bot import LineBot
    from .role import Role


class Plant(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]

    roles: Mapped[list["Role"]] = relationship(back_populates="plants", secondary="role_plants")

    line_bots: Mapped[list["LineBot"]] = relationship(
        back_populates="plants", secondary="plant_bots"
    )
