from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Literal

from src.seedwork.domain.value_objects import GenericUUID
from ..domain.value_objects import (
    WorkOrderType,
    WorkOrderStatus,
    RecurrenceType,
    IntervalUnit,
    EndRuleType,
)


@dataclass(kw_only=True)
class WorkOrderDto:
    id: GenericUUID
    type: WorkOrderType
    status: WorkOrderStatus
    info: str
    maintenance_rule_id: GenericUUID
    device_name: str | None = None
    plant_name: str | None = None
    assignee_name: str | None = None
    dispatched_at: datetime
    expect_completed_at: datetime | None = None
    picture_ids: list[GenericUUID] = field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None = None
    completed_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancelled_message: str | None = None
    creator: str | None = None
    is_overdue: bool = False
    remark: str | None = None


@dataclass(kw_only=True)
class MaintenanceRuleDto:
    id: GenericUUID
    title: str
    info: str
    device_id: GenericUUID
    device_name: str | None = None
    plant_name: str | None = None
    remark: str | None = None
    recurrence_type: RecurrenceType | None = None
    recurrence_period: int | None = None
    recurrence_unit: IntervalUnit | None = None
    start_at: date
    end_rule_type: EndRuleType | None = None
    end_rule_value: int | date | None = None
    dispatched_at: time
    created_at: datetime
    rejected_message: str | None = None
    reviewed_at: datetime | None = None
    cancelled_at: datetime | None = None
    remain_status: Literal["ongoing", "terminated"] | None
    work_orders: list[WorkOrderDto] = field(default_factory=list)
    created_by_id: GenericUUID | None = None
    creator: str | None = None
    is_overdue: bool = False


@dataclass(kw_only=True)
class AuditLogDto:
    id: GenericUUID
    action: str
    occurred_on: datetime
    occurred_by: str
    reason: str | None = None


@dataclass(kw_only=True)
class CancelledWorkOrderDto:
    id: GenericUUID
    device_name: str | None = None
    dispatched_at: datetime
    cancelled_at: datetime | None = None
    canceller: str | None = None
    cancelled_message: str | None = None


@dataclass(kw_only=True)
class CancelledMaintenanceRuleDto:
    id: GenericUUID
    title: str
    recurrence_type: RecurrenceType | None = None
    remain_status: Literal["ongoing", "terminated"] | None
    cancelled_at: datetime | None = None
    canceller: str | None = None
    cancelled_message: str | None = None
    cancelled_work_orders: list[CancelledWorkOrderDto] = field(default_factory=list)


@dataclass(kw_only=True)
class MaintenanceRuleUserDto:
    id: GenericUUID
    name: str | None = None


@dataclass(kw_only=True)
class PlantNotificationDto:
    id: GenericUUID
    email_notify: bool
    line_notify: bool
    reject_notify: bool
    dispatch_notify: bool
    dispatch_offset_minutes: int | None = None
    dispatch_notify_at: time | None = None
    overdue_notify: bool
    overdue_offset_minutes: int | None = None
    overdue_notify_at: time | None = None
    cancel_notify: bool
