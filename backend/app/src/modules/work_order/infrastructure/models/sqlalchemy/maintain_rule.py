from datetime import datetime, time
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import (
    Base,
    OperationMixin,
    SoftDeleteMixin,
    TimestampMixin,
)

from ....domain.value_objects import (
    EndRuleType,
    IntervalUnit,
    MaintainRuleStatus,
    RecurrenceType,
    WorkOrderType,
)

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User
    from src.modules.iot_infra.infrastructure.models import Node

    from .maintain_rule_exception import MaintainRuleException
    from .work_order_instant_cache import WorkOrderInstantCache


class MaintainRule(Base, OperationMixin, SoftDeleteMixin, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    work_order_type: Mapped[WorkOrderType] = mapped_column(Enum(WorkOrderType), nullable=False)
    status: Mapped[MaintainRuleStatus] = mapped_column(Enum(MaintainRuleStatus), nullable=False)
    title: Mapped[str] = mapped_column(nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column(nullable=True)
    start_at: Mapped[datetime] = mapped_column(nullable=False)
    dispatch_at: Mapped[time] = mapped_column(nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(nullable=True)
    rejected_message: Mapped[str | None] = mapped_column(nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(nullable=True)
    cancelled_message: Mapped[str | None] = mapped_column(nullable=True)
    last_triggered_at: Mapped[datetime | None] = mapped_column(nullable=True)
    occurrences: Mapped[int] = mapped_column(nullable=False, default=0)
    recurrence_type: Mapped[RecurrenceType | None] = mapped_column(
        Enum(RecurrenceType), nullable=True
    )
    recurrence_period: Mapped[int | None] = mapped_column(nullable=True)
    recurrence_unit: Mapped[IntervalUnit | None] = mapped_column(Enum(IntervalUnit), nullable=True)
    end_rule_type: Mapped[EndRuleType | None] = mapped_column(Enum(EndRuleType), nullable=True)
    end_rule_value: Mapped[int | None] = mapped_column(nullable=True)

    device_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"))
    device: Mapped["Node"] = relationship(back_populates="maintain_rules")

    created_by: Mapped["User | None"] = relationship(foreign_keys="MaintainRule.created_by_id")

    maintain_rule_exceptions: Mapped[list["MaintainRuleException"]] = relationship(
        back_populates="maintain_rule"
    )

    instant_caches: Mapped[list["WorkOrderInstantCache"]] = relationship(
        back_populates="maintain_rule", cascade="all, delete-orphan"
    )
