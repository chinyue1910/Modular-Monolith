from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .alert_record import AlertRecord
    from src.modules.iot_infra.infrastructure.models import SensorTag


class ObservedValue(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    value: Mapped[float | None] = mapped_column(nullable=True)
    trigger: Mapped[bool] = mapped_column(nullable=False)

    alert_record_id: Mapped[UUID] = mapped_column(ForeignKey("alert_records.id"), nullable=False)
    alert_record: Mapped["AlertRecord"] = relationship(back_populates="observed_values")

    sensor_tag_id: Mapped[UUID] = mapped_column(ForeignKey("sensor_tags.id"), nullable=False)
    sensor_tag: Mapped["SensorTag"] = relationship()
