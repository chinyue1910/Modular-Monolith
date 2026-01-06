from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Node

    from .maintenance_rule import MaintenanceRule


class WorkOrderInstantCache(Base, TimestampMixin, SoftDeleteMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    recurrence_at: Mapped[datetime] = mapped_column(nullable=False)
    dispatched_at: Mapped[datetime] = mapped_column(nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column()
    search_vector: Mapped[TSVECTOR] = mapped_column(TSVECTOR, nullable=False)
    reminder_version: Mapped[int] = mapped_column(nullable=False)

    device_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id"), nullable=False)
    device: Mapped["Node"] = relationship()

    maintenance_rule_id: Mapped[UUID] = mapped_column(
        ForeignKey("maintenance_rules.id"), nullable=False
    )
    maintenance_rule: Mapped["MaintenanceRule"] = relationship(back_populates="instant_caches")
