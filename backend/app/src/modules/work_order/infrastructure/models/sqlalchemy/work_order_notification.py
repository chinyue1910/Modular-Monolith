from datetime import time
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Plant


class WorkOrderNotification(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    email_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    line_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    reject_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    dispatch_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    dispatch_offset_minutes: Mapped[int | None] = mapped_column(default=None, nullable=True)
    dispatch_notify_at: Mapped[time | None] = mapped_column(default=None, nullable=True)
    overdue_notify: Mapped[bool] = mapped_column(default=False, nullable=False)
    overdue_offset_minutes: Mapped[int | None] = mapped_column(default=None, nullable=True)
    overdue_notify_at: Mapped[time | None] = mapped_column(default=None, nullable=True)
    cancel_notify: Mapped[bool] = mapped_column(default=False, nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id"))
    plant: Mapped["Plant"] = relationship(back_populates="work_order_notifications")
