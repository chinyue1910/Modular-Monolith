from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, time
from enum import StrEnum
from typing import override

from dateutil.relativedelta import relativedelta

from src.seedwork.domain.value_objects import ValueObject


class WorkOrderType(StrEnum):
    maintenance = "maintenance"
    incident = "incident"


class WorkOrderStatus(StrEnum):
    scheduled = "scheduled"
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class MaintenanceRuleStatus(StrEnum):
    under_review = "under_review"
    rejected = "rejected"
    draft = "draft"
    approved = "approved"
    cancelled = "cancelled"


class RecurrenceType(StrEnum):
    interval_days = "interval_days"
    running_hours = "running_hours"


class IntervalUnit(StrEnum):
    days = "days"
    weeks = "weeks"
    months = "months"
    quarters = "quarters"
    years = "years"


class EndRuleType(StrEnum):
    times = "times"
    until = "until"


class RemainStatus(StrEnum):
    ongoing = "ongoing"
    completed = "completed"
    cancelled = "cancelled"


@dataclass(kw_only=True, frozen=True)
class WorkOrderInfo(ValueObject):
    info: str = field(metadata={"description": "工單標題"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True, frozen=True)
class ProcessLifeCycle(ValueObject):
    dispatched_at: datetime = field(
        default_factory=datetime.now, metadata={"description": "派工時間"}
    )
    started_at: datetime | None = field(default=None, metadata={"description": "開始時間"})
    expect_completed_at: datetime | None = field(
        default=None, metadata={"description": "預計完成時間"}
    )
    completed_at: datetime | None = field(default=None, metadata={"description": "完成時間"})
    cancelled_at: datetime | None = field(default=None, metadata={"description": "取消時間"})
    cancelled_message: str | None = field(default=None, metadata={"description": "取消原因"})


@dataclass(kw_only=True, frozen=True)
class MaintenanceRuleInfo(ValueObject):
    title: str = field(metadata={"description": "維護規則名稱"})
    info: str = field(metadata={"description": "工單內容"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True, frozen=True)
class ReviewLifeCycle(ValueObject):
    approved_at: datetime | None = field(default=None, metadata={"description": "審核時間"})
    rejected_at: datetime | None = field(default=None, metadata={"description": "駁回時間"})
    rejected_message: str | None = field(default=None, metadata={"description": "駁回原因"})
    cancelled_at: datetime | None = field(default=None, metadata={"description": "取消時間"})
    cancelled_message: str | None = field(default=None, metadata={"description": "取消原因"})

    @property
    def reviewed_at(self) -> datetime | None:
        return self.approved_at or self.rejected_at


@dataclass(kw_only=True, frozen=True)
class TriggerLifeCycle(ValueObject):
    last_triggered_at: datetime | None = field(
        default=None, metadata={"description": "最後觸發時間"}
    )
    last_completed_at: datetime | None = field(
        default=None, metadata={"description": "最後完成、關閉時間"}
    )
    occurrences: int = field(default=0, metadata={"description": "已觸發次數"})

    @property
    def can_trigger(self) -> bool:
        if self.last_triggered_at is None:
            return True

        if self.last_completed_at is None:
            return False

        return self.last_completed_at > self.last_triggered_at


@dataclass(kw_only=True, frozen=True)
class RecurrenceRule(ValueObject, ABC):
    type: RecurrenceType = field(metadata={"description": "重複類型"})


@dataclass(kw_only=True, frozen=True)
class IntervalDaysRule(RecurrenceRule):
    period: int = field(metadata={"description": "間隔"})
    unit: IntervalUnit = field(metadata={"description": "間隔單位"})

    def __init__(self, period: int, unit: IntervalUnit):
        super().__init__(type=RecurrenceType.interval_days)
        object.__setattr__(self, "period", period)
        object.__setattr__(self, "unit", unit)

    @property
    def delta(self) -> relativedelta:
        match self.unit:
            case IntervalUnit.days:
                return relativedelta(days=self.period)
            case IntervalUnit.weeks:
                return relativedelta(weeks=self.period)
            case IntervalUnit.months:
                return relativedelta(months=self.period)
            case IntervalUnit.quarters:
                return relativedelta(months=3 * self.period)
            case IntervalUnit.years:
                return relativedelta(years=self.period)


@dataclass(kw_only=True, frozen=True)
class RunningHoursRule(RecurrenceRule):
    hours: int = field(metadata={"description": "間隔小時"})

    def __init__(self, hours: int):
        super().__init__(type=RecurrenceType.running_hours)
        object.__setattr__(self, "hours", hours)

    def should_trigger(self, running_accumulated_hours: float | None = None) -> bool:
        if running_accumulated_hours is None:
            running_accumulated_hours = 0
        return running_accumulated_hours >= self.hours


@dataclass(kw_only=True, frozen=True)
class EndRule(ValueObject, ABC):
    type: EndRuleType = field(metadata={"description": "結束類型"})

    @abstractmethod
    def is_finished(self, occurrences: int) -> bool:
        raise NotImplementedError()


@dataclass(kw_only=True, frozen=True)
class TimesEndRule(EndRule):
    times: int = field(metadata={"description": "結束次數"})

    def __init__(self, times: int):
        super().__init__(type=EndRuleType.times)
        object.__setattr__(self, "times", times)

    @override
    def is_finished(self, occurrences: int) -> bool:
        return occurrences >= self.times


@dataclass(kw_only=True, frozen=True)
class UntilEndRule(EndRule):
    end_at: date = field(metadata={"description": "結束日期"})

    def __init__(self, end_at: date):
        super().__init__(type=EndRuleType.until)
        object.__setattr__(self, "end_at", end_at)

    @override
    def is_finished(self, occurrences: int) -> bool:
        return date.today() > self.end_at


@dataclass(kw_only=True, frozen=True)
class NotificationConfig(ValueObject):
    offset_minutes: int = field(metadata={"description": "提前分鐘"})
    notify_at: time | None = field(default=None, metadata={"description": "通知時間"})

    def __post_init__(self):
        if self.offset_minutes >= 60 * 24 and self.notify_at is None:
            raise ValueError("offset_minutes must be less than 60 * 24 if notify_at is None")

    @property
    def delta(self) -> relativedelta:
        if self.offset_minutes >= 60 * 24 and self.notify_at is not None:
            return relativedelta(
                days=self.offset_minutes // 60 // 24,
                hour=self.notify_at.hour,
                minute=self.notify_at.minute,
            )
        else:
            return relativedelta(minutes=self.offset_minutes)
