from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class TimeSeries(Base):
    timestamp: Mapped[datetime] = mapped_column(nullable=False, primary_key=True)
    value: Mapped[float | None] = mapped_column(nullable=True)

    sensor_tag_id: Mapped[UUID] = mapped_column(
        ForeignKey("sensor_tags.id", ondelete="CASCADE"), primary_key=True
    )
