from dataclasses import dataclass, field
from datetime import datetime, time

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEventSource
from src.seedwork.domain.value_objects import GenericUUID

from ..events import MaintainRuleCreatedEvent
from ..value_objects import (
    EndRule,
    EndRuleType,
    IntervalDaysRule,
    IntervalUnit,
    MaintainRuleInfo,
    ReviewLifeCycle,
    MaintainRuleStatus,
    RecurrenceRule,
    RecurrenceType,
    RunningHoursRule,
    TimesEndRule,
    UntilEndRule,
    TriggerLifeCycle,
)
from .creator import Creator
from .device import Device


@dataclass(kw_only=True)
class MaintainRule(EventSourced):
    device: Device = field(metadata={"description": "相關設備"})
    status: MaintainRuleStatus = field(
        default=MaintainRuleStatus.draft, metadata={"description": "維護規則狀態"}
    )
    info: MaintainRuleInfo = field(metadata={"description": "維護規則資訊"})
    start_time: datetime = field(metadata={"description": "開始時間"})
    dispatch_time: time = field(metadata={"description": "派工時間"})
    review_life_cycle: ReviewLifeCycle = field(
        default_factory=ReviewLifeCycle, metadata={"description": "審核生命週期"}
    )
    trigger_life_cycle: TriggerLifeCycle = field(
        default_factory=TriggerLifeCycle, metadata={"description": "觸發生命週期"}
    )
    recurrence_rule: RecurrenceRule | None = field(metadata={"description": "重複規則"})
    end_rule: EndRule | None = field(metadata={"description": "結束規則"})
    work_order_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "關聯工單 ID 列表"}
    )
    creator: Creator | None = field(default=None, repr=False, metadata={"description": "建立者"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )

    @property
    def is_overdue(self) -> bool:
        if self.status in {MaintainRuleStatus.approved, MaintainRuleStatus.cancelled}:
            return False

        return self.start_time < datetime.now()

    @property
    def is_finished(self) -> bool:
        if self.recurrence_rule is None and self.end_rule is None:
            return True

        if self.end_rule is not None:
            match self.end_rule.type:
                case EndRuleType.times:
                    if isinstance(self.end_rule, TimesEndRule):
                        return self.end_rule.is_finished(self.trigger_life_cycle.occurrences)
                case EndRuleType.until:
                    if isinstance(self.end_rule, UntilEndRule):
                        return self.end_rule.is_finished(self.trigger_life_cycle.occurrences)

        return False

    @staticmethod
    def create(
        device_id: GenericUUID,
        title: str,
        info: str,
        start_time: datetime,
        dispatch_time: time,
        remark: str | None = None,
        recurrence_type: RecurrenceType | None = None,
        recurrence_period: int | None = None,
        recurrence_unit: IntervalUnit | None = None,
        end_rule_type: EndRuleType | None = None,
        end_rule_value: int | datetime | None = None,
    ) -> "MaintainRule":
        maintain_rule = MaintainRule(
            id=GenericUUID.next_id(),
            device=Device(id=device_id),
            info=MaintainRuleInfo(title=title, info=info, remark=remark),
            start_time=start_time,
            dispatch_time=dispatch_time,
            recurrence_rule=(
                IntervalDaysRule(period=recurrence_period, unit=recurrence_unit)
                if recurrence_type == RecurrenceType.interval_days
                and (recurrence_period and recurrence_unit)
                else (
                    RunningHoursRule(hours=recurrence_period)
                    if recurrence_type == RecurrenceType.running_hours and recurrence_period
                    else None
                )
            ),
            end_rule=(
                TimesEndRule(times=end_rule_value)
                if end_rule_type == EndRuleType.times and isinstance(end_rule_value, int)
                else (
                    UntilEndRule(end_time=end_rule_value)
                    if end_rule_type == EndRuleType.until and isinstance(end_rule_value, datetime)
                    else None
                )
            ),
        )
        event = MaintainRuleCreatedEvent(
            aggregate_id=maintain_rule.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleCreatedEvent.__name__,
            version=maintain_rule._version + 1,
            device_id=device_id,
            title=title,
            info=info,
            remark=remark,
            recurrence_type=recurrence_type,
            recurrence_period=recurrence_period,
            recurrence_unit=recurrence_unit,
            end_rule_type=end_rule_type,
            end_rule_value=end_rule_value,
        )
        maintain_rule.register_event(event)
        maintain_rule.apply(event)

        return maintain_rule

    def apply(self, event: DomainEventSource):
        match event.event_type:
            case MaintainRuleCreatedEvent.__name__:
                self._when_maintain_rule_created(
                    MaintainRuleCreatedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        device_id=event.payload["device_id"],
                        title=event.payload["title"],
                        info=event.payload["info"],
                        remark=event.payload["remark"],
                        recurrence_type=event.payload["recurrence_type"],
                        recurrence_period=event.payload["recurrence_period"],
                        recurrence_unit=event.payload["recurrence_unit"],
                        end_rule_type=event.payload["end_rule_type"],
                        end_rule_value=event.payload["end_rule_value"],
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_maintain_rule_created(self, event: MaintainRuleCreatedEvent):
        self.device = Device(id=event.device_id)
        self.info = MaintainRuleInfo(title=event.title, info=event.info, remark=event.remark)
        match event.recurrence_type:
            case RecurrenceType.interval_days:
                if not event.recurrence_period or not event.recurrence_unit:
                    raise ValueError(
                        "IntervalDaysRule requires recurrence_period and recurrence_unit"
                    )
                self.recurrence_rule = IntervalDaysRule(
                    period=event.recurrence_period,
                    unit=event.recurrence_unit,
                )
            case RecurrenceType.running_hours:
                if not event.recurrence_period:
                    raise ValueError("RunningHoursRule requires recurrence_period as hours (int)")
                self.recurrence_rule = RunningHoursRule(hours=event.recurrence_period)
            case _:
                pass

        match event.end_rule_type:
            case EndRuleType.times:
                if not event.end_rule_value or not isinstance(event.end_rule_value, int):
                    raise ValueError("TimesEndRule requires end_rule_value as times (int)")
                self.end_rule = TimesEndRule(times=event.end_rule_value)
            case EndRuleType.until:
                if not isinstance(event.end_rule_value, datetime):
                    raise ValueError("UntilEndRule requires end_rule_value as until (datetime)")
                self.end_rule = UntilEndRule(end_time=event.end_rule_value)
            case _:
                pass
