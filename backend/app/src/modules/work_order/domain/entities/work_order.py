from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import final, override

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    WorkOrderAssignedEvent,
    WorkOrderCancelledEvent,
    WorkOrderCompletedEvent,
    WorkOrderCreatedEvent,
    WorkOrderImageUploadedEvent,
    WorkOrderStartedEvent,
    WorkOrderOverdueScheduledEvent,
)
from ..rules import (
    OnlyPendingAndInProgresWorkOrderCanBeCancelledRule,
    OnlyInProgresWorkOrderCanBeCompletedRule,
    OnlyPendingWorkOrderCanBeModifiedRule,
    OnlyPendingWorkOrderCanBeStartedRule,
    WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule,
)
from ..value_objects import (
    WorkOrderInfo,
    ProcessLifeCycle,
    WorkOrderStatus,
    WorkOrderType,
    NotificationConfig,
)
from .device import Device
from .audit_log import AuditLog


@final
@dataclass(kw_only=True)
class WorkOrder(EventSourced):
    type: WorkOrderType = field(metadata={"description": "工單類型"})
    device: Device = field(metadata={"description": "相關設備"})
    status: WorkOrderStatus = field(
        default=WorkOrderStatus.pending, metadata={"description": "工單狀態"}
    )
    info: WorkOrderInfo = field(metadata={"description": "工單資訊"})
    process_life_cycle: ProcessLifeCycle = field(metadata={"description": "工單進度"})
    assignee: str | None = field(default=None, metadata={"description": "受派人"})
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )
    picture_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "工單相關圖片 ID 列表"}
    )
    audit_logs: list[AuditLog] = field(
        default_factory=list, metadata={"description": "操作日誌列表"}
    )

    @property
    def is_overdue(self) -> bool:
        if self.status != WorkOrderStatus.in_progress:
            return False

        return (
            self.process_life_cycle.expect_completed_at is not None
            and datetime.now() > self.process_life_cycle.expect_completed_at
        )

    @property
    def is_completed(self) -> bool:
        return self.status == WorkOrderStatus.completed

    @property
    def created_event(self) -> AuditLog | None:
        created_event = next(
            (
                audit_log
                for audit_log in self.audit_logs
                if audit_log.event_type == WorkOrderCreatedEvent.__name__
            ),
            None,
        )
        return created_event

    @property
    def cancelled_event(self) -> AuditLog | None:
        cancelled_event = next(
            (
                audit_log
                for audit_log in self.audit_logs
                if audit_log.event_type == WorkOrderCancelledEvent.__name__
            ),
            None,
        )
        return cancelled_event

    @staticmethod
    def create(
        maintenance_rule_id: GenericUUID,
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        info: str,
        dispatched_at: datetime,
        remark: str | None = None,
    ) -> "WorkOrder":
        work_order = WorkOrder(
            id=GenericUUID.next_id(),
            type=work_order_type,
            device=Device(id=device_id),
            info=WorkOrderInfo(info=info, remark=remark),
            process_life_cycle=ProcessLifeCycle(dispatched_at=dispatched_at),
            maintenance_rule_id=maintenance_rule_id,
        )

        event = WorkOrderCreatedEvent(
            aggregate_id=work_order.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderCreatedEvent.__name__,
            version=work_order._version + 1,
            work_order_type=work_order_type,
            device_id=device_id,
            info=info,
            remark=remark,
            dispatched_at=dispatched_at,
            maintenance_rule_id=maintenance_rule_id,
        )
        work_order.register_event(event)
        work_order.apply(event)

        return work_order

    def assign(
        self,
        assignee: str | None,
        expect_completed_at: datetime | None,
        remark: str | None = None,
        picture_ids: list[GenericUUID] | None = None,
    ):
        self.check_rule(OnlyPendingWorkOrderCanBeModifiedRule(work_order=self))
        event = WorkOrderAssignedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderAssignedEvent.__name__,
            version=self._version + 1,
            assignee=assignee,
            expect_completed_at=expect_completed_at,
            remark=remark,
            picture_ids=picture_ids,
        )
        self.register_event(event)
        self.apply(event)

    def upload_image(self, image_id: GenericUUID) -> None:
        event = WorkOrderImageUploadedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderImageUploadedEvent.__name__,
            version=self._version + 1,
            image_id=image_id,
        )
        self.register_event(event)
        self.apply(event)

    def start(self, remark: str | None = None, picture_ids: list[GenericUUID] | None = None):
        self.check_rule(OnlyPendingWorkOrderCanBeStartedRule(work_order=self))
        self.check_rule(
            WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule(work_order=self)
        )

        event = WorkOrderStartedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderStartedEvent.__name__,
            version=self._version + 1,
            remark=remark,
            picture_ids=picture_ids,
        )
        self.register_event(event)
        self.apply(event)

    def complete(self, remark: str | None = None, picture_ids: list[GenericUUID] | None = None):
        self.check_rule(OnlyInProgresWorkOrderCanBeCompletedRule(work_order=self))

        event = WorkOrderCompletedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderCompletedEvent.__name__,
            version=self._version + 1,
            remark=remark,
            picture_ids=picture_ids,
        )
        self.register_event(event)
        self.apply(event)

    def cancel(self, message: str | None = None):
        self.check_rule(OnlyPendingAndInProgresWorkOrderCanBeCancelledRule(work_order=self))

        event = WorkOrderCancelledEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderCancelledEvent.__name__,
            version=self._version + 1,
            message=message,
        )
        self.register_event(event)
        self.apply(event)

    def schedule_overdue(self, overdue_notify_config: NotificationConfig) -> None:
        if self.process_life_cycle.expect_completed_at is None:
            return

        if (
            eta := self.process_life_cycle.expect_completed_at - overdue_notify_config.delta
        ) < datetime.now():
            return

        event = WorkOrderOverdueScheduledEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderOverdueScheduledEvent.__name__,
            version=self._version + 1,
            eta=eta,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEvent):
        match event.event_type:
            case WorkOrderCreatedEvent.__name__:
                self._when_work_order_created(
                    WorkOrderCreatedEvent(
                        **asdict(event.default_dict),
                        work_order_type=event.payload["work_order_type"],
                        device_id=event.payload["device_id"],
                        info=event.payload["info"],
                        remark=event.payload["remark"],
                        dispatched_at=event.payload["dispatched_at"],
                        maintenance_rule_id=event.payload["maintenance_rule_id"],
                    )
                )
            case WorkOrderAssignedEvent.__name__:
                self._when_work_order_assigned(
                    WorkOrderAssignedEvent(
                        **asdict(event.default_dict),
                        assignee=event.payload["assignee"],
                        expect_completed_at=event.payload["expect_completed_at"],
                        remark=event.payload["remark"],
                        picture_ids=event.payload["picture_ids"],
                    )
                )
            case WorkOrderStartedEvent.__name__:
                self._when_work_order_started(
                    WorkOrderStartedEvent(
                        **asdict(event.default_dict),
                        remark=event.payload["remark"],
                        picture_ids=event.payload["picture_ids"],
                    )
                )
            case WorkOrderCompletedEvent.__name__:
                self._when_work_order_completed(
                    WorkOrderCompletedEvent(
                        **asdict(event.default_dict),
                        remark=event.payload["remark"],
                        picture_ids=event.payload["picture_ids"],
                    )
                )
            case WorkOrderCancelledEvent.__name__:
                self._when_work_order_cancelled(
                    WorkOrderCancelledEvent(
                        **asdict(event.default_dict), message=event.payload["message"]
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_work_order_created(self, event: WorkOrderCreatedEvent):
        self.type = event.work_order_type
        self.device = Device(id=event.device_id)
        self.info = WorkOrderInfo(info=event.info, remark=event.remark)
        self.process_life_cycle = ProcessLifeCycle(dispatched_at=event.dispatched_at)
        self.maintenance_rule_id = event.maintenance_rule_id

    def _when_work_order_assigned(self, event: WorkOrderAssignedEvent):
        self.assignee = event.assignee
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
        self.picture_ids = event.picture_ids
        self.process_life_cycle = ProcessLifeCycle(
            dispatched_at=self.process_life_cycle.dispatched_at,
            expect_completed_at=event.expect_completed_at,
        )

    def _when_work_order_started(self, event: WorkOrderStartedEvent):
        self.status = WorkOrderStatus.in_progress
        self.process_life_cycle = ProcessLifeCycle(
            dispatched_at=self.process_life_cycle.dispatched_at,
            started_at=event.occurred_on,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
        self.picture_ids = event.picture_ids

    def _when_work_order_completed(self, event: WorkOrderCompletedEvent):
        self.status = WorkOrderStatus.completed
        self.process_life_cycle = ProcessLifeCycle(
            dispatched_at=self.process_life_cycle.dispatched_at,
            started_at=self.process_life_cycle.started_at,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
            completed_at=event.occurred_on,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
        self.picture_ids = event.picture_ids

    def _when_work_order_cancelled(self, event: WorkOrderCancelledEvent):
        self.status = WorkOrderStatus.cancelled
        self.process_life_cycle = ProcessLifeCycle(
            dispatched_at=self.process_life_cycle.dispatched_at,
            started_at=self.process_life_cycle.started_at,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
            completed_at=self.process_life_cycle.completed_at,
            cancelled_at=event.occurred_on,
            cancelled_message=event.message,
        )
