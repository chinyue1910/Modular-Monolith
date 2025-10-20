from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base, OperationMixin, TimestampMixin


class MonthlyUsageStandard(Base, TimestampMixin, OperationMixin):
    id: Mapped[int] = mapped_column(primary_key=True)
    month: Mapped[str] = mapped_column(nullable=False)
    standard: Mapped[float] = mapped_column(nullable=False)

    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))

    __table_args__ = (
        UniqueConstraint("plant_id", "month", name="uq_plant_monthly_usage_standard"),
    )
