from dataclasses import dataclass, field
from datetime import datetime, time
from typing import final, override

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    MaintainRuleApprovedEvent,
    MaintainRuleCreatedEvent,
    MaintainRuleDeletedEvent,
    MaintainRuleExceptionCreatedEvent,
    MaintainRuleResubmittedEvent,
    MaintainRuleRevokedEvent,
    MaintainRuleUpdatedEvent,
    MaintainRuleRejectedEvent,
    MaintainRuleAddRejectMessageEvent,
)
from ..rules import (
    MaintainRuleCanOnlyBeDeletedByCreatorRule,
    MaintainRuleCanOnlyBeResubmittedByCreatorRule,
    MaintainRuleCanOnlyBeRevokedByCreatorRule,
    MaintainRuleCanOnlyBeUpdatedByCreatorRule,
    OnlyDraftMaintainRuleCanBeDeletedRule,
    OnlyDraftMaintainRuleCanBeResubmittedRule,
    OnlyDraftOrRejectedMaintainRuleCanBeUpdatedRule,
    OnlyUnderReviewMaintainRuleCanBeRevokedRule,
    OnlyUnderReviewMaintainRuleCanBeApprovedRule,
    OnlyUnderReviewMaintainRuleCanBeRejectedRule,
    OnlyRejectedMaintainRuleCanAddRejectMessageRule,
)
from ..value_objects import (
    EndRule,
    EndRuleType,
    IntervalDaysRule,
    IntervalUnit,
    MaintainRuleInfo,
    MaintainRuleStatus,
    RecurrenceRule,
    RecurrenceType,
    ReviewLifeCycle,
    RunningHoursRule,
    TimesEndRule,
    TriggerLifeCycle,
    UntilEndRule,
    WorkOrderType,
)
from .creator import Creator
from .device import Device
from .maintain_rule_exception import MaintainRuleException


@final
@dataclass(kw_only=True)
class MaintainRule(EventSourced):
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    device: Device = field(metadata={"description": "相關設備"})
    status: MaintainRuleStatus = field(
        default=MaintainRuleStatus.under_review, metadata={"description": "維護規則狀態"}
    )
    info: MaintainRuleInfo = field(metadata={"description": "維護規則資訊"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatch_at: time = field(metadata={"description": "派工時間"})
    review_life_cycle: ReviewLifeCycle = field(
        default_factory=ReviewLifeCycle, metadata={"description": "審核生命週期"}
    )
    trigger_life_cycle: TriggerLifeCycle = field(
        default_factory=TriggerLifeCycle, metadata={"description": "觸發生命週期"}
    )
    recurrence_rule: RecurrenceRule | None = field(metadata={"description": "重複規則"})
    end_rule: EndRule | None = field(metadata={"description": "結束規則"})
    is_deleted: bool = field(default=False, metadata={"description": "是否已刪除"})
    maintain_rule_exceptions: list[MaintainRuleException] = field(
        default_factory=list, metadata={"description": "關聯維護規則異常列表"}
    )
    creator: Creator | None = field(default=None, repr=False, metadata={"description": "建立者"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )

    @property
    def is_overdue(self) -> bool:
        if self.status in {MaintainRuleStatus.approved, MaintainRuleStatus.cancelled}:
            return False

        return self.start_at < datetime.now()

    @property
    def is_finished(self) -> bool:
        if self.recurrence_rule is None and self.end_rule is None:
            return True

        if isinstance(self.end_rule, TimesEndRule):
            return self.end_rule.is_finished(self.trigger_life_cycle.occurrences)

        if isinstance(self.end_rule, UntilEndRule):
            return self.end_rule.is_finished(self.trigger_life_cycle.occurrences)

        return False

    @property
    def is_recurring(self) -> bool:
        return self.recurrence_rule is not None

    @staticmethod
    def create(
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        title: str,
        info: str,
        start_at: datetime,
        dispatch_at: time,
        current_user_id: GenericUUID,
        remark: str | None = None,
        recurrence_type: RecurrenceType | None = None,
        recurrence_period: int | None = None,
        recurrence_unit: IntervalUnit | None = None,
        end_rule_type: EndRuleType | None = None,
        end_rule_value: int | datetime | None = None,
    ) -> "MaintainRule":
        maintain_rule = MaintainRule(
            work_order_type=work_order_type,
            device=Device(id=device_id),
            info=MaintainRuleInfo(title=title, info=info, remark=remark),
            start_at=start_at,
            dispatch_at=dispatch_at,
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
                    UntilEndRule(end_at=end_rule_value)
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
            work_order_type=work_order_type,
            device_id=device_id,
            title=title,
            info=info,
            start_at=start_at,
            dispatch_at=dispatch_at,
            remark=remark,
            recurrence_type=recurrence_type,
            recurrence_period=recurrence_period,
            recurrence_unit=recurrence_unit,
            end_rule_type=end_rule_type,
            end_rule_value=end_rule_value,
            created_by_id=current_user_id,
        )
        maintain_rule.register_event(event)
        maintain_rule.apply(event)

        return maintain_rule

    def add_exception_onduplicate_key_update(
        self,
        recurrence_at: datetime,
        info: str,
        device_id: GenericUUID,
        dispatch_at: datetime,
        is_cancelled: bool,
        remark: str | None = None,
    ):
        event = MaintainRuleExceptionCreatedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleExceptionCreatedEvent.__name__,
            version=self._version + 1,
            recurrence_at=recurrence_at,
            info=info,
            remark=remark,
            device_id=device_id,
            dispatch_at=dispatch_at,
            is_cancelled=is_cancelled,
        )
        self.register_event(event)
        self.apply(event)

    def revoke(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintainRuleCanOnlyBeRevokedByCreatorRule(
                maintain_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyUnderReviewMaintainRuleCanBeRevokedRule(maintain_rule=self))
        event = MaintainRuleRevokedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleRevokedEvent.__name__,
            version=self._version + 1,
            revoked_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def resubmit(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintainRuleCanOnlyBeResubmittedByCreatorRule(
                maintain_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyDraftMaintainRuleCanBeResubmittedRule(maintain_rule=self))
        event = MaintainRuleResubmittedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleResubmittedEvent.__name__,
            version=self._version + 1,
            resubmitted_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def update(
        self,
        title: str,
        info: str,
        start_at: datetime,
        dispatch_at: time,
        current_user_id: GenericUUID,
        remark: str | None = None,
        recurrence_period: int | None = None,
        recurrence_unit: IntervalUnit | None = None,
        end_rule_type: EndRuleType | None = None,
        end_rule_value: int | datetime | None = None,
    ):
        self.check_rule(
            MaintainRuleCanOnlyBeUpdatedByCreatorRule(
                maintain_rule=self, current_user_id=current_user_id
            ),
        )
        self.check_rule(
            OnlyDraftOrRejectedMaintainRuleCanBeUpdatedRule(maintain_rule=self),
        )

        if isinstance(self.recurrence_rule, IntervalDaysRule) and not (
            recurrence_period and recurrence_unit
        ):
            raise ValueError("IntervalDaysRule requires recurrence_period and recurrence_unit")

        if isinstance(self.recurrence_rule, RunningHoursRule) and not recurrence_period:
            raise ValueError("RunningHoursRule requires recurrence_period")

        if isinstance(self.end_rule, TimesEndRule) and not isinstance(end_rule_value, int):
            raise ValueError("TimesEndRule requires end_rule_value as times (int)")

        if isinstance(self.end_rule, UntilEndRule) and not isinstance(end_rule_value, datetime):
            raise ValueError("UntilEndRule requires end_rule_value as until (datetime)")

        event = MaintainRuleUpdatedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleUpdatedEvent.__name__,
            version=self._version + 1,
            title=title,
            info=info,
            start_at=start_at,
            dispatch_at=dispatch_at,
            remark=remark,
            recurrence_period=recurrence_period,
            recurrence_unit=recurrence_unit,
            end_rule_type=end_rule_type,
            end_rule_value=end_rule_value,
            updated_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def delete(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintainRuleCanOnlyBeDeletedByCreatorRule(
                maintain_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyDraftMaintainRuleCanBeDeletedRule(maintain_rule=self))
        event = MaintainRuleDeletedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleDeletedEvent.__name__,
            version=self._version + 1,
            deleted_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def approve(self, current_user_id: GenericUUID):
        self.check_rule(OnlyUnderReviewMaintainRuleCanBeApprovedRule(maintain_rule=self))
        event = MaintainRuleApprovedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleApprovedEvent.__name__,
            version=self._version + 1,
            approved_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def reject(self, message: str, current_user_id: GenericUUID):
        self.check_rule(OnlyUnderReviewMaintainRuleCanBeRejectedRule(maintain_rule=self))
        event = MaintainRuleRejectedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleRejectedEvent.__name__,
            version=self._version + 1,
            message=message,
            rejected_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def add_reject_message(self, message: str, current_user_id: GenericUUID):
        self.check_rule(OnlyRejectedMaintainRuleCanAddRejectMessageRule(maintain_rule=self))
        event = MaintainRuleAddRejectMessageEvent(
            aggregate_id=self.id,
            aggregate_type=MaintainRule.__name__,
            event_type=MaintainRuleAddRejectMessageEvent.__name__,
            version=self._version + 1,
            message=message,
            created_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEvent):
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
                        work_order_type=event.payload["work_order_type"],
                        device_id=event.payload["device_id"],
                        title=event.payload["title"],
                        info=event.payload["info"],
                        start_at=event.payload["start_at"],
                        dispatch_at=event.payload["dispatch_at"],
                        remark=event.payload["remark"],
                        recurrence_type=event.payload["recurrence_type"],
                        recurrence_period=event.payload["recurrence_period"],
                        recurrence_unit=event.payload["recurrence_unit"],
                        end_rule_type=event.payload["end_rule_type"],
                        end_rule_value=event.payload["end_rule_value"],
                        created_by_id=event.payload["created_by_id"],
                    )
                )
            case MaintainRuleExceptionCreatedEvent.__name__:
                self._when_maintain_rule_exception_created(
                    MaintainRuleExceptionCreatedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        recurrence_at=event.payload["recurrence_at"],
                        info=event.payload["info"],
                        device_id=event.payload["device_id"],
                        dispatch_at=event.payload["dispatch_at"],
                        remark=event.payload["remark"],
                        is_cancelled=event.payload["is_cancelled"],
                    )
                )
            case MaintainRuleRevokedEvent.__name__:
                self._when_maintain_rule_revoked()
            case MaintainRuleResubmittedEvent.__name__:
                self._when_maintain_rule_resubmitted()
            case MaintainRuleUpdatedEvent.__name__:
                self._when_maintain_rule_updated(
                    MaintainRuleUpdatedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        title=event.payload["title"],
                        info=event.payload["info"],
                        start_at=event.payload["start_at"],
                        dispatch_at=event.payload["dispatch_at"],
                        remark=event.payload["remark"],
                        recurrence_period=event.payload["recurrence_period"],
                        recurrence_unit=event.payload["recurrence_unit"],
                        end_rule_type=event.payload["end_rule_type"],
                        end_rule_value=event.payload["end_rule_value"],
                        updated_by_id=event.payload["updated_by_id"],
                    )
                )
            case MaintainRuleDeletedEvent.__name__:
                self._when_maintain_rule_deleted()
            case MaintainRuleApprovedEvent.__name__:
                self._when_maintain_rule_approved(
                    MaintainRuleApprovedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        approved_by_id=event.payload["approved_by_id"],
                    )
                )
            case MaintainRuleRejectedEvent.__name__:
                self._when_maintain_rule_rejected(
                    MaintainRuleRejectedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        message=event.payload["message"],
                        rejected_by_id=event.payload["rejected_by_id"],
                    )
                )
            case MaintainRuleAddRejectMessageEvent.__name__:
                self._when_maintain_rule_add_reject_message(
                    MaintainRuleAddRejectMessageEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        message=event.payload["message"],
                        created_by_id=event.payload["created_by_id"],
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_maintain_rule_created(self, event: MaintainRuleCreatedEvent):
        self.work_order_type = event.work_order_type
        self.device = Device(id=event.device_id)
        self.info = MaintainRuleInfo(title=event.title, info=event.info, remark=event.remark)
        self.start_at = event.start_at
        self.dispatch_at = event.dispatch_at
        self.creator = Creator(id=event.created_by_id)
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
                self.end_rule = UntilEndRule(end_at=event.end_rule_value)
            case _:
                pass

    def _when_maintain_rule_exception_created(self, event: MaintainRuleExceptionCreatedEvent):
        exception = next(
            (
                exception
                for exception in self.maintain_rule_exceptions
                if exception.recurrence_at == event.recurrence_at
            ),
            None,
        )
        if exception is not None:
            exception.update(
                info=event.info,
                device_id=event.device_id,
                dispatch_at=event.dispatch_at,
                is_cancelled=event.is_cancelled,
                remark=event.remark,
            )
        else:
            maintain_rule_exception = MaintainRuleException.create(
                recurrence_at=event.recurrence_at,
                info=event.info,
                device_id=event.device_id,
                dispatch_at=event.dispatch_at,
                is_cancelled=event.is_cancelled,
                remark=event.remark,
            )
            self.maintain_rule_exceptions.append(maintain_rule_exception)

    def _when_maintain_rule_revoked(self):
        self.status = MaintainRuleStatus.draft

    def _when_maintain_rule_resubmitted(self):
        self.status = MaintainRuleStatus.under_review
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=None,
            rejected_at=None,
            rejected_message=None,
            cancelled_at=None,
            cancelled_message=None,
        )

    def _when_maintain_rule_updated(self, event: MaintainRuleUpdatedEvent):
        self.info = MaintainRuleInfo(title=event.title, info=event.info, remark=event.remark)
        self.start_at = event.start_at
        self.dispatch_at = event.dispatch_at
        if self.recurrence_rule is not None:
            match self.recurrence_rule.type:
                case RecurrenceType.interval_days:
                    if not event.recurrence_period or not event.recurrence_unit:
                        raise ValueError(
                            "IntervalDaysRule requires recurrence_period and recurrence_unit"
                        )
                    self.recurrence_rule = IntervalDaysRule(
                        period=event.recurrence_period, unit=event.recurrence_unit
                    )
                case RecurrenceType.running_hours:
                    if not event.recurrence_period:
                        raise ValueError(
                            "RunningHoursRule requires recurrence_period as hours (int)"
                        )
                    self.recurrence_rule = RunningHoursRule(hours=event.recurrence_period)

        if self.end_rule is not None:
            match event.end_rule_type:
                case EndRuleType.times:
                    if not event.end_rule_value or not isinstance(event.end_rule_value, int):
                        raise ValueError("TimesEndRule requires end_rule_value as times (int)")
                    self.end_rule = TimesEndRule(times=event.end_rule_value)
                case EndRuleType.until:
                    if not isinstance(event.end_rule_value, datetime):
                        raise ValueError("UntilEndRule requires end_rule_value as until (datetime)")
                    self.end_rule = UntilEndRule(end_at=event.end_rule_value)
                case _:
                    pass

    def _when_maintain_rule_deleted(self):
        self.is_deleted = True

    def _when_maintain_rule_approved(self, event: MaintainRuleApprovedEvent):
        self.status = MaintainRuleStatus.approved
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=event.occurred_on,
            rejected_at=self.review_life_cycle.rejected_at,
            rejected_message=self.review_life_cycle.rejected_message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )

    def _when_maintain_rule_rejected(self, event: MaintainRuleRejectedEvent):
        self.status = MaintainRuleStatus.rejected
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=self.review_life_cycle.approved_at,
            rejected_at=event.occurred_on,
            rejected_message=event.message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )

    def _when_maintain_rule_add_reject_message(self, event: MaintainRuleAddRejectMessageEvent):
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=self.review_life_cycle.approved_at,
            rejected_at=self.review_life_cycle.rejected_at,
            rejected_message=event.message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )
