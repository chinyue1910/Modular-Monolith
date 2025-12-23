from datetime import date, datetime, time
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ColumnElement, Enum, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.ext.hybrid import hybrid_property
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
    MaintenanceRuleStatus,
    RecurrenceType,
    WorkOrderType,
)

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User
    from src.modules.iot_infra.infrastructure.models import Node

    from .maintenance_rule_exception import MaintenanceRuleException
    from .work_order import WorkOrder
    from .work_order_instant_cache import WorkOrderInstantCache


class MaintenanceRule(Base, OperationMixin, SoftDeleteMixin, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    work_order_type: Mapped[WorkOrderType] = mapped_column(Enum(WorkOrderType), nullable=False)
    status: Mapped[MaintenanceRuleStatus] = mapped_column(
        Enum(MaintenanceRuleStatus), nullable=False
    )
    title: Mapped[str] = mapped_column(nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column(nullable=True)
    start_at: Mapped[date] = mapped_column(nullable=False)
    dispatched_at: Mapped[time] = mapped_column(nullable=False)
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
    search_vector: Mapped[TSVECTOR] = mapped_column(TSVECTOR, nullable=False)

    device_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"))
    device: Mapped["Node"] = relationship(back_populates="maintenance_rules")

    created_by: Mapped["User | None"] = relationship(foreign_keys="MaintenanceRule.created_by_id")

    maintenance_rule_exceptions: Mapped[list["MaintenanceRuleException"]] = relationship(
        back_populates="maintenance_rule"
    )

    instant_caches: Mapped[list["WorkOrderInstantCache"]] = relationship(
        back_populates="maintenance_rule", cascade="all, delete-orphan"
    )

    work_orders: Mapped[list["WorkOrder"]] = relationship(
        back_populates="maintenance_rule", cascade="all, delete-orphan"
    )

    __table_args__: tuple[Index, Index] = (
        Index(
            "idx_maintenance_rule_search_vector",
            "search_vector",
            postgresql_using="gin",
            postgresql_ops={"search_vector": "gin_trgm_ops"},
        ),
        Index("idx_maintenance_rule_reviewed_at", func.coalesce("approved_at", "rejected_at")),
    )

    @hybrid_property
    def reviewed_at(self) -> datetime | None:
        return self.approved_at or self.rejected_at

    @reviewed_at.expression
    def _reviewed_at_expression(cls) -> ColumnElement[datetime | None]:
        return func.coalesce(cls.approved_at, cls.rejected_at)

    @hybrid_property
    def is_recurrence(self) -> bool:
        return self.recurrence_type is not None

    @is_recurrence.expression
    def _is_recurrence_expression(cls) -> ColumnElement[bool]:
        return cls.recurrence_type.isnot(None)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportAttributeAccessIssue, reportOptionalMemberAccess]
