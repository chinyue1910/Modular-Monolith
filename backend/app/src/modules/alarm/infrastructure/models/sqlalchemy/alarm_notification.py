from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Plant


class AlarmNotification(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    email_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    line_notify: Mapped[bool] = mapped_column(default=False, nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id"))
    plant: Mapped["Plant"] = relationship(back_populates="alarm_notifications")
