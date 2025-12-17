from dataclasses import dataclass, field
from datetime import datetime
from typing import override
from dateutil.relativedelta import relativedelta
from abc import ABC, abstractmethod
from enum import StrEnum

from src.seedwork.domain.value_objects import ValueObject


class WorkOrderType(StrEnum):
    maintenance = "maintenance"
    temporary = "temporary"


class WorkOrderStatus(StrEnum):
    scheduled = "scheduled"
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
    dispatch_at: datetime = field(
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
class MaintainRuleInfo(ValueObject):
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
    occurrences: int = field(default=0, metadata={"description": "已觸發次數"})


@dataclass(kw_only=True, frozen=True)
class RecurrenceRule(ValueObject, ABC):
    type: RecurrenceType = field(metadata={"description": "重複類型"})

    @abstractmethod
    def should_trigger(
        self,
        last_triggered: datetime,
        current_time: datetime,
        running_accumulated_hours: float | None = None,
    ) -> bool:
        raise NotImplementedError()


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

    @override
    def should_trigger(
        self,
        last_triggered: datetime,
        current_time: datetime,
        running_accumulated_hours: float | None = None,
    ) -> bool:
        next_triggered = last_triggered + self.delta
        return current_time >= next_triggered


@dataclass(kw_only=True, frozen=True)
class RunningHoursRule(RecurrenceRule):
    hours: int = field(metadata={"description": "間隔小時"})

    def __init__(self, hours: int):
        super().__init__(type=RecurrenceType.running_hours)
        object.__setattr__(self, "hours", hours)

    @override
    def should_trigger(
        self,
        last_triggered: datetime,
        current_time: datetime,
        running_accumulated_hours: float | None = None,
    ) -> bool:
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
    end_at: datetime = field(metadata={"description": "結束時間"})

    def __init__(self, end_at: datetime):
        super().__init__(type=EndRuleType.until)
        object.__setattr__(self, "end_at", end_at)

    @override
    def is_finished(self, occurrences: int) -> bool:
        return datetime.now() >= self.end_at
