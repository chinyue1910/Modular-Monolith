from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time
from typing import final, override

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    MaintenanceRuleAddRejectMessageEvent,
    MaintenanceRuleApprovedEvent,
    MaintenanceRuleCancelledEvent,
    MaintenanceRuleCreatedEvent,
    MaintenanceRuleDeletedEvent,
    MaintenanceRuleExceptionCreatedEvent,
    MaintenanceRuleRejectedEvent,
    MaintenanceRuleResubmittedEvent,
    MaintenanceRuleRevokedEvent,
    MaintenanceRuleUpdatedEvent,
    MaintenanceRuleVirtualWorkOrderScheduledEvent,
    MaintenanceRuleVirtualWorkOrderMaterializedEvent,
)
from ..rules import (
    MaintenanceRuleCanOnlyBeDeletedByCreatorRule,
    MaintenanceRuleCanOnlyBeResubmittedByCreatorRule,
    MaintenanceRuleCanOnlyBeRevokedByCreatorRule,
    MaintenanceRuleCanOnlyBeUpdatedByCreatorRule,
    OnlyApprovedMaintenanceRuleCanBeCancelledRule,
    OnlyDraftMaintenanceRuleCanBeDeletedRule,
    OnlyDraftMaintenanceRuleCanBeResubmittedRule,
    OnlyDraftOrRejectedMaintenanceRuleCanBeUpdatedRule,
    OnlyRejectedMaintenanceRuleCanAddRejectMessageRule,
    OnlyUnderReviewMaintenanceRuleCanBeApprovedRule,
    OnlyUnderReviewMaintenanceRuleCanBeRejectedRule,
    OnlyUnderReviewMaintenanceRuleCanBeRevokedRule,
)
from ..value_objects import (
    EndRule,
    EndRuleType,
    IntervalDaysRule,
    IntervalUnit,
    MaintenanceRuleInfo,
    MaintenanceRuleStatus,
    NotificationConfig,
    RecurrenceRule,
    RecurrenceType,
    ReviewLifeCycle,
    RunningHoursRule,
    TimesEndRule,
    UntilEndRule,
    WorkOrderType,
)
from .audit_log import AuditLog
from .device import Device
from .maintenance_rule_exception import MaintenanceRuleException


@final
@dataclass(kw_only=True)
class MaintenanceRule(EventSourced):
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    device: Device = field(metadata={"description": "相關設備"})
    status: MaintenanceRuleStatus = field(
        default=MaintenanceRuleStatus.under_review, metadata={"description": "維護規則狀態"}
    )
    info: MaintenanceRuleInfo = field(metadata={"description": "維護規則資訊"})
    start_at: date = field(metadata={"description": "開始日期"})
    dispatched_at: time = field(metadata={"description": "派工時間"})
    review_life_cycle: ReviewLifeCycle = field(
        default_factory=ReviewLifeCycle, metadata={"description": "審核生命週期"}
    )
    recurrence_rule: RecurrenceRule | None = field(metadata={"description": "重複規則"})
    end_rule: EndRule | None = field(metadata={"description": "結束規則"})
    is_deleted: bool = field(default=False, metadata={"description": "是否已刪除"})
    maintenance_rule_exceptions: list[MaintenanceRuleException] = field(
        default_factory=list, metadata={"description": "關聯維護規則異常列表"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )
    audit_logs: list[AuditLog] = field(
        default_factory=list, metadata={"description": "操作日誌列表"}
    )

    @property
    def begin_at(self) -> datetime:
        return datetime.combine(self.start_at, self.dispatched_at)

    @property
    def is_overdue(self) -> bool:
        if self.status in {MaintenanceRuleStatus.approved, MaintenanceRuleStatus.cancelled}:
            return False

        return self.start_at < date.today()

    def check_finished(self, occurrences: int) -> bool:
        if self.recurrence_rule is None and self.end_rule is None:
            return True

        if isinstance(self.end_rule, TimesEndRule):
            return self.end_rule.is_finished(occurrences)

        if isinstance(self.end_rule, UntilEndRule):
            return self.end_rule.is_finished()

        return False

    @property
    def is_recurring(self) -> bool:
        return self.recurrence_rule is not None

    @property
    def created_event(self) -> AuditLog | None:
        return next(
            (
                audit_log
                for audit_log in self.audit_logs
                if audit_log.event_type == MaintenanceRuleCreatedEvent.__name__
            ),
            None,
        )

    @property
    def rejected_event(self) -> AuditLog | None:
        return next(
            (
                audit_log
                for audit_log in self.audit_logs
                if audit_log.event_type == MaintenanceRuleRejectedEvent.__name__
            ),
            None,
        )

    @property
    def cancelled_event(self) -> AuditLog | None:
        return next(
            (
                audit_log
                for audit_log in self.audit_logs
                if audit_log.event_type == MaintenanceRuleCancelledEvent.__name__
            ),
            None,
        )

    @staticmethod
    def create(
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        title: str,
        info: str,
        start_at: date,
        dispatched_at: time,
        remark: str | None = None,
        recurrence_type: RecurrenceType | None = None,
        recurrence_period: int | None = None,
        recurrence_unit: IntervalUnit | None = None,
        end_rule_type: EndRuleType | None = None,
        end_rule_value: int | date | None = None,
    ) -> "MaintenanceRule":
        maintenance_rule = MaintenanceRule(
            work_order_type=work_order_type,
            device=Device(id=device_id),
            info=MaintenanceRuleInfo(title=title, info=info, remark=remark),
            start_at=start_at,
            dispatched_at=dispatched_at,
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
                    if end_rule_type == EndRuleType.until and isinstance(end_rule_value, date)
                    else None
                )
            ),
        )
        event = MaintenanceRuleCreatedEvent(
            aggregate_id=maintenance_rule.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleCreatedEvent.__name__,
            version=maintenance_rule._version + 1,
            work_order_type=work_order_type,
            device_id=device_id,
            title=title,
            info=info,
            start_at=start_at,
            dispatched_at=dispatched_at,
            remark=remark,
            recurrence_type=recurrence_type,
            recurrence_period=recurrence_period,
            recurrence_unit=recurrence_unit,
            end_rule_type=end_rule_type,
            end_rule_value=end_rule_value,
        )
        maintenance_rule.register_event(event)
        maintenance_rule.apply(event)

        return maintenance_rule

    def add_exception_onduplicate_key_update(
        self,
        recurrence_at: datetime,
        info: str,
        device_id: GenericUUID,
        dispatched_at: datetime,
        is_cancelled: bool,
        remark: str | None = None,
    ):
        event = MaintenanceRuleExceptionCreatedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleExceptionCreatedEvent.__name__,
            version=self._version + 1,
            recurrence_at=recurrence_at,
            info=info,
            remark=remark,
            device_id=device_id,
            dispatched_at=dispatched_at,
            is_cancelled=is_cancelled,
        )
        self.register_event(event)
        self.apply(event)

    def revoke(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintenanceRuleCanOnlyBeRevokedByCreatorRule(
                maintenance_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyUnderReviewMaintenanceRuleCanBeRevokedRule(maintenance_rule=self))
        event = MaintenanceRuleRevokedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleRevokedEvent.__name__,
            version=self._version + 1,
        )
        self.register_event(event)
        self.apply(event)

    def resubmit(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintenanceRuleCanOnlyBeResubmittedByCreatorRule(
                maintenance_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyDraftMaintenanceRuleCanBeResubmittedRule(maintenance_rule=self))
        event = MaintenanceRuleResubmittedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleResubmittedEvent.__name__,
            version=self._version + 1,
        )
        self.register_event(event)
        self.apply(event)

    def update(
        self,
        device_id: GenericUUID,
        title: str,
        info: str,
        start_at: date,
        dispatched_at: time,
        current_user_id: GenericUUID,
        remark: str | None = None,
        recurrence_period: int | None = None,
        recurrence_unit: IntervalUnit | None = None,
        end_rule_type: EndRuleType | None = None,
        end_rule_value: int | date | None = None,
    ):
        self.check_rule(
            MaintenanceRuleCanOnlyBeUpdatedByCreatorRule(
                maintenance_rule=self, current_user_id=current_user_id
            ),
        )
        self.check_rule(
            OnlyDraftOrRejectedMaintenanceRuleCanBeUpdatedRule(maintenance_rule=self),
        )

        if isinstance(self.recurrence_rule, IntervalDaysRule) and not (
            recurrence_period and recurrence_unit
        ):
            raise ValueError("IntervalDaysRule requires recurrence_period and recurrence_unit")

        if isinstance(self.recurrence_rule, RunningHoursRule) and not recurrence_period:
            raise ValueError("RunningHoursRule requires recurrence_period")

        if isinstance(self.end_rule, TimesEndRule) and not isinstance(end_rule_value, int):
            raise ValueError("TimesEndRule requires end_rule_value as times (int)")

        if isinstance(self.end_rule, UntilEndRule) and not isinstance(end_rule_value, date):
            raise ValueError("UntilEndRule requires end_rule_value as until (date)")

        event = MaintenanceRuleUpdatedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleUpdatedEvent.__name__,
            version=self._version + 1,
            device_id=device_id,
            title=title,
            info=info,
            start_at=start_at,
            dispatched_at=dispatched_at,
            remark=remark,
            recurrence_period=recurrence_period,
            recurrence_unit=recurrence_unit,
            end_rule_type=end_rule_type,
            end_rule_value=end_rule_value,
        )
        self.register_event(event)
        self.apply(event)

    def delete(self, current_user_id: GenericUUID):
        self.check_rule(
            MaintenanceRuleCanOnlyBeDeletedByCreatorRule(
                maintenance_rule=self, current_user_id=current_user_id
            )
        )
        self.check_rule(OnlyDraftMaintenanceRuleCanBeDeletedRule(maintenance_rule=self))
        event = MaintenanceRuleDeletedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleDeletedEvent.__name__,
            version=self._version + 1,
        )
        self.register_event(event)
        self.apply(event)

    def approve(self):
        self.check_rule(OnlyUnderReviewMaintenanceRuleCanBeApprovedRule(maintenance_rule=self))
        event = MaintenanceRuleApprovedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleApprovedEvent.__name__,
            version=self._version + 1,
        )
        self.register_event(event)
        self.apply(event)

    def reject(self, message: str):
        self.check_rule(OnlyUnderReviewMaintenanceRuleCanBeRejectedRule(maintenance_rule=self))
        event = MaintenanceRuleRejectedEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleRejectedEvent.__name__,
            version=self._version + 1,
            message=message,
        )
        self.register_event(event)
        self.apply(event)

    def add_reject_message(self, message: str):
        self.check_rule(OnlyRejectedMaintenanceRuleCanAddRejectMessageRule(maintenance_rule=self))
        event = MaintenanceRuleAddRejectMessageEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleAddRejectMessageEvent.__name__,
            version=self._version + 1,
            message=message,
        )
        self.register_event(event)
        self.apply(event)

    def cancel(self, message: str):
        self.check_rule(OnlyApprovedMaintenanceRuleCanBeCancelledRule(maintenance_rule=self))
        event = MaintenanceRuleCancelledEvent(
            aggregate_id=self.id,
            aggregate_type=MaintenanceRule.__name__,
            event_type=MaintenanceRuleCancelledEvent.__name__,
            version=self._version + 1,
            message=message,
        )
        self.register_event(event)
        self.apply(event)

    def materialize_virtual_work_order(self, recurrence_at: datetime) -> None:
        if (
            exception := next(
                (
                    exception
                    for exception in self.maintenance_rule_exceptions
                    if exception.recurrence_at == recurrence_at
                ),
                None,
            )
        ) is not None and exception.is_cancelled:
            return

        if (
            eta := recurrence_at if exception is None else exception.dispatched_at
        ) < datetime.now():
            return

        event = MaintenanceRuleVirtualWorkOrderMaterializedEvent(
            aggregate_id=self.id,
            aggregate_type=self.__class__.__name__,
            event_type=MaintenanceRuleVirtualWorkOrderMaterializedEvent.__name__,
            version=self._version + 1,
            eta=eta,
            recurrence_at=recurrence_at,
        )
        self.register_event(event)
        self.apply(event)

    def schedule_virtual_work_order(
        self, recurrence_at: datetime, dispatch_notify_config: NotificationConfig
    ) -> None:
        if (
            exception := next(
                (
                    exception
                    for exception in self.maintenance_rule_exceptions
                    if exception.recurrence_at == recurrence_at
                ),
                None,
            )
        ) is not None and exception.is_cancelled:
            return

        dispatched_at = recurrence_at if exception is None else exception.dispatched_at
        if (eta := dispatched_at - dispatch_notify_config.delta) < datetime.now():
            return

        event = MaintenanceRuleVirtualWorkOrderScheduledEvent(
            aggregate_id=self.id,
            aggregate_type=self.__class__.__name__,
            event_type=MaintenanceRuleVirtualWorkOrderScheduledEvent.__name__,
            version=self._version + 1,
            eta=eta,
            recurrence_at=recurrence_at,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEvent):
        match event.event_type:
            case MaintenanceRuleCreatedEvent.__name__:
                self._when_maintenance_rule_created(
                    MaintenanceRuleCreatedEvent(
                        **asdict(event.default_dict),
                        work_order_type=event.payload["work_order_type"],
                        device_id=event.payload["device_id"],
                        title=event.payload["title"],
                        info=event.payload["info"],
                        start_at=event.payload["start_at"],
                        dispatched_at=event.payload["dispatched_at"],
                        remark=event.payload["remark"],
                        recurrence_type=event.payload["recurrence_type"],
                        recurrence_period=event.payload["recurrence_period"],
                        recurrence_unit=event.payload["recurrence_unit"],
                        end_rule_type=event.payload["end_rule_type"],
                        end_rule_value=event.payload["end_rule_value"],
                    )
                )
            case MaintenanceRuleExceptionCreatedEvent.__name__:
                self._when_maintenance_rule_exception_created(
                    MaintenanceRuleExceptionCreatedEvent(
                        **asdict(event.default_dict),
                        recurrence_at=event.payload["recurrence_at"],
                        info=event.payload["info"],
                        device_id=event.payload["device_id"],
                        dispatched_at=event.payload["dispatched_at"],
                        remark=event.payload["remark"],
                        is_cancelled=event.payload["is_cancelled"],
                    )
                )
            case MaintenanceRuleRevokedEvent.__name__:
                self._when_maintenance_rule_revoked()
            case MaintenanceRuleResubmittedEvent.__name__:
                self._when_maintenance_rule_resubmitted()
            case MaintenanceRuleUpdatedEvent.__name__:
                self._when_maintenance_rule_updated(
                    MaintenanceRuleUpdatedEvent(
                        **asdict(event.default_dict),
                        device_id=event.payload["device_id"],
                        title=event.payload["title"],
                        info=event.payload["info"],
                        start_at=event.payload["start_at"],
                        dispatched_at=event.payload["dispatched_at"],
                        remark=event.payload["remark"],
                        recurrence_period=event.payload["recurrence_period"],
                        recurrence_unit=event.payload["recurrence_unit"],
                        end_rule_type=event.payload["end_rule_type"],
                        end_rule_value=event.payload["end_rule_value"],
                    )
                )
            case MaintenanceRuleDeletedEvent.__name__:
                self._when_maintenance_rule_deleted()
            case MaintenanceRuleApprovedEvent.__name__:
                self._when_maintenance_rule_approved(
                    MaintenanceRuleApprovedEvent(**asdict(event.default_dict))
                )
            case MaintenanceRuleRejectedEvent.__name__:
                self._when_maintenance_rule_rejected(
                    MaintenanceRuleRejectedEvent(
                        **asdict(event.default_dict), message=event.payload["message"]
                    )
                )
            case MaintenanceRuleAddRejectMessageEvent.__name__:
                self._when_maintenance_rule_add_reject_message(
                    MaintenanceRuleAddRejectMessageEvent(
                        **asdict(event.default_dict), message=event.payload["message"]
                    )
                )
            case MaintenanceRuleCancelledEvent.__name__:
                self._when_maintenance_rule_cancelled(
                    MaintenanceRuleCancelledEvent(
                        **asdict(event.default_dict), message=event.payload["message"]
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_maintenance_rule_created(self, event: MaintenanceRuleCreatedEvent):
        self.work_order_type = event.work_order_type
        self.device = Device(id=event.device_id)
        self.info = MaintenanceRuleInfo(title=event.title, info=event.info, remark=event.remark)
        self.start_at = event.start_at
        self.dispatched_at = event.dispatched_at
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
                if not isinstance(event.end_rule_value, date):
                    raise ValueError("UntilEndRule requires end_rule_value as until (date)")
                self.end_rule = UntilEndRule(end_at=event.end_rule_value)
            case _:
                pass

    def _when_maintenance_rule_exception_created(self, event: MaintenanceRuleExceptionCreatedEvent):
        exception = next(
            (
                exception
                for exception in self.maintenance_rule_exceptions
                if exception.recurrence_at == event.recurrence_at
            ),
            None,
        )
        if exception is not None:
            exception.update(
                info=event.info,
                device_id=event.device_id,
                dispatched_at=event.dispatched_at,
                is_cancelled=event.is_cancelled,
                remark=event.remark,
            )
        else:
            maintenance_rule_exception = MaintenanceRuleException.create(
                recurrence_at=event.recurrence_at,
                info=event.info,
                device_id=event.device_id,
                dispatched_at=event.dispatched_at,
                is_cancelled=event.is_cancelled,
                remark=event.remark,
            )
            self.maintenance_rule_exceptions.append(maintenance_rule_exception)

    def _when_maintenance_rule_revoked(self):
        self.status = MaintenanceRuleStatus.draft

    def _when_maintenance_rule_resubmitted(self):
        self.status = MaintenanceRuleStatus.under_review
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=None,
            rejected_at=None,
            rejected_message=None,
            cancelled_at=None,
            cancelled_message=None,
        )

    def _when_maintenance_rule_updated(self, event: MaintenanceRuleUpdatedEvent):
        self.device = Device(id=event.device_id)
        self.info = MaintenanceRuleInfo(title=event.title, info=event.info, remark=event.remark)
        self.start_at = event.start_at
        self.dispatched_at = event.dispatched_at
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

    def _when_maintenance_rule_deleted(self):
        self.is_deleted = True

    def _when_maintenance_rule_approved(self, event: MaintenanceRuleApprovedEvent):
        self.status = MaintenanceRuleStatus.approved
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=event.occurred_on,
            rejected_at=self.review_life_cycle.rejected_at,
            rejected_message=self.review_life_cycle.rejected_message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )

    def _when_maintenance_rule_rejected(self, event: MaintenanceRuleRejectedEvent):
        self.status = MaintenanceRuleStatus.rejected
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=self.review_life_cycle.approved_at,
            rejected_at=event.occurred_on,
            rejected_message=event.message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )

    def _when_maintenance_rule_add_reject_message(
        self, event: MaintenanceRuleAddRejectMessageEvent
    ):
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=self.review_life_cycle.approved_at,
            rejected_at=self.review_life_cycle.rejected_at,
            rejected_message=event.message,
            cancelled_at=self.review_life_cycle.cancelled_at,
            cancelled_message=self.review_life_cycle.cancelled_message,
        )

    def _when_maintenance_rule_cancelled(self, event: MaintenanceRuleCancelledEvent):
        self.status = MaintenanceRuleStatus.cancelled
        self.review_life_cycle = ReviewLifeCycle(
            approved_at=self.review_life_cycle.approved_at,
            rejected_at=self.review_life_cycle.rejected_at,
            rejected_message=self.review_life_cycle.rejected_message,
            cancelled_at=event.occurred_on,
            cancelled_message=event.message,
        )
