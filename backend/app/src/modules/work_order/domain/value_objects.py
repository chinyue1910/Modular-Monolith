from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod
from enum import StrEnum

from src.seedwork.domain.value_objects import ValueObject


class WorkOrderType(StrEnum):
    maintenance = "maintenance"
    temporary = "temporary"


class WorkOrderStatus(StrEnum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class MaintainRuleStatus(StrEnum):
    under_review = "under_review"
    rejected = "rejected"
    draft = "draft"
    approved = "approved"
    cancelled = "cancelled"


class RecurrenceType(StrEnum):
    interval_days = "interval_days"
    running_hours = "running_hours"


class EndRuleType(StrEnum):
    times = "times"
    until = "until"


@dataclass(kw_only=True, frozen=True)
class WorkOrderInfo(ValueObject):
    title: str = field(metadata={"description": "工單標題"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True, frozen=True)
class WorkOrderLifeCycle(ValueObject):
    dispatch_time: datetime = field(
        default_factory=datetime.now, metadata={"description": "派工時間"}
    )
    cancelled_time: datetime | None = field(default=None, metadata={"description": "取消時間"})
    accepted_time: datetime | None = field(default=None, metadata={"description": "接單時間"})
    started_time: datetime | None = field(default=None, metadata={"description": "開始時間"})
    expect_completed_time: datetime | None = field(
        default=None, metadata={"description": "預計完成時間"}
    )
    closed_time: datetime | None = field(default=None, metadata={"description": "結案時間"})
    completed_time: datetime | None = field(default=None, metadata={"description": "完成時間"})


@dataclass(kw_only=True, frozen=True)
class MaintainRuleInfo(ValueObject):
    name: str = field(metadata={"description": "維護規則名稱"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True, frozen=True)
class MaintainRuleLifeCycle(ValueObject):
    approved_time: datetime | None = field(default=None, metadata={"description": "審核時間"})
    rejected_time: datetime | None = field(default=None, metadata={"description": "駁回時間"})
    rejected_message: str | None = field(default=None, metadata={"description": "駁回原因"})
    cancelled_time: datetime | None = field(default=None, metadata={"description": "取消時間"})
    cancelled_message: str | None = field(default=None, metadata={"description": "取消原因"})


@dataclass(kw_only=True, frozen=True)
class RecurrenceRule(ValueObject):
    type: RecurrenceType = field(metadata={"description": "重複類型"})


@dataclass(kw_only=True, frozen=True)
class IntervalDaysRule(RecurrenceRule):

@dataclass(kw_only=True, frozen=True)
class EndRule(ValueObject):
    type: EndRuleType = field(metadata={"description": "結束類型"})