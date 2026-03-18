from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Plant


class ContractedDemand(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    effective_date: Mapped[date] = mapped_column(nullable=False)
    demand_kw: Mapped[float] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id"), nullable=False)
    plant: Mapped["Plant"] = relationship(back_populates="contracted_demands")
