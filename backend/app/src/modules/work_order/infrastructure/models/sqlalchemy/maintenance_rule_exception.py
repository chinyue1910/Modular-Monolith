from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .maintenance_rule import MaintenanceRule
    from .work_order_instant_cache import WorkOrderInstantCache
    from src.modules.iot_infra.infrastructure.models import Node


class MaintenanceRuleException(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    recurrence_at: Mapped[datetime] = mapped_column(nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column(nullable=True)
    dispatched_at: Mapped[datetime] = mapped_column(nullable=False)
    is_cancelled: Mapped[bool] = mapped_column(nullable=False)

    device_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id"))
    device: Mapped["Node"] = relationship()

    work_order_instant_cache_id: Mapped[UUID] = mapped_column(
        ForeignKey("work_order_instant_caches.id")
    )
    work_order_instant_cache: Mapped["WorkOrderInstantCache"] = relationship()

    maintenance_rule_id: Mapped[UUID] = mapped_column(ForeignKey("maintenance_rules.id"))
    maintenance_rule: Mapped["MaintenanceRule"] = relationship(
        back_populates="maintenance_rule_exceptions"
    )
