from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base
from ....domain.value_objects import EmissionFactorCategory

if TYPE_CHECKING:
    from .plant import Plant


class EmissionFactor(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    category: Mapped[EmissionFactorCategory] = mapped_column(
        Enum(EmissionFactorCategory), nullable=False
    )
    factor: Mapped[float] = mapped_column(nullable=False)
    unit: Mapped[str] = mapped_column(nullable=False)
    effective_date: Mapped[date] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id"))
    plant: Mapped["Plant"] = relationship(back_populates="emission_factors")
