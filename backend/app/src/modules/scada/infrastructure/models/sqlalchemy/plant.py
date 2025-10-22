from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .scada import Scada


class Plant(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)

    scadas: Mapped[list["Scada"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
