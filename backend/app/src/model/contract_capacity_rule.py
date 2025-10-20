from datetime import date

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base, OperationMixin, TimestampMixin


class ContractCapacityRule(Base, TimestampMixin, OperationMixin):
    id: Mapped[int] = mapped_column(primary_key=True)
    start_date: Mapped[date] = mapped_column(nullable=False)
    contract_capacity: Mapped[float] = mapped_column(nullable=False)

    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))

    __table_args__ = (
        UniqueConstraint("plant_id", "start_date", name="uq_plant_contract_capacity"),
    )
