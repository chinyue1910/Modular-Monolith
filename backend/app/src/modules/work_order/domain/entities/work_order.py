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
)
from ..rules import (
    OnlyPendingAndInProgresWorkOrderCanBeCancelledRule,
    OnlyInProgresWorkOrderCanBeCompletedRule,
    OnlyPendingWorkOrderCanBeModifiedRule,
    OnlyDispatchedWorkOrderCanBeUploadedImageRule,
    OnlyPendingWorkOrderCanBeStartedRule,
    WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule,
)
from ..value_objects import WorkOrderInfo, ProcessLifeCycle, WorkOrderStatus, WorkOrderType
from .creator import Creator
from .device import Device


@final
@dataclass(kw_only=True)
class WorkOrder(EventSourced):
    type: WorkOrderType = field(metadata={"description": "工單類型"})
    device: Device = field(metadata={"description": "相關設備"})
    status: WorkOrderStatus = field(metadata={"description": "工單狀態"})
    info: WorkOrderInfo = field(metadata={"description": "工單資訊"})
    process_life_cycle: ProcessLifeCycle = field(metadata={"description": "工單進度"})
    assignee: str | None = field(default=None, metadata={"description": "受派人"})
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    creator: Creator | None = field(default=None, repr=False, metadata={"description": "建立者"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )
    pictures: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "工單相關圖片 ID 列表"}
    )

    @property
    def is_overdue(self) -> bool:
        if self.status in {WorkOrderStatus.completed, WorkOrderStatus.cancelled}:
            return False

        return (
            self.process_life_cycle.expect_completed_at is not None
            and datetime.now() > self.process_life_cycle.expect_completed_at
        )

    @staticmethod
    def create(
        maintain_rule_id: GenericUUID,
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        info: str,
        dispatch_at: datetime,
        remark: str | None = None,
    ) -> "WorkOrder":
        work_order = WorkOrder(
            id=GenericUUID.next_id(),
            type=work_order_type,
            status=WorkOrderStatus.scheduled
            if dispatch_at > datetime.now()
            else WorkOrderStatus.pending,
            device=Device(id=device_id),
            info=WorkOrderInfo(info=info, remark=remark),
            process_life_cycle=ProcessLifeCycle(dispatch_at=dispatch_at),
            maintain_rule_id=maintain_rule_id,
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
            dispatch_at=dispatch_at,
            maintain_rule_id=maintain_rule_id,
        )
        work_order.register_event(event)
        work_order.apply(event)

        return work_order

    def assign(
        self,
        assignee: str | None,
        expect_completed_at: datetime | None,
        remark: str | None = None,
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
        )
        self.register_event(event)
        self.apply(event)

    def upload_image(self, image_id: GenericUUID) -> None:
        self.check_rule(OnlyDispatchedWorkOrderCanBeUploadedImageRule(work_order=self))
        event = WorkOrderImageUploadedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderImageUploadedEvent.__name__,
            version=self._version + 1,
            image_id=image_id,
        )
        self.register_event(event)
        self.apply(event)

    def start(self, remark: str | None = None):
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
        )
        self.register_event(event)
        self.apply(event)

    def complete(self, remark: str | None = None):
        self.check_rule(OnlyInProgresWorkOrderCanBeCompletedRule(work_order=self))

        event = WorkOrderCompletedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderCompletedEvent.__name__,
            version=self._version + 1,
            remark=remark,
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
                        dispatch_at=event.payload["dispatch_at"],
                        maintain_rule_id=event.payload["maintain_rule_id"],
                    )
                )
            case WorkOrderAssignedEvent.__name__:
                self._when_work_order_assigned(
                    WorkOrderAssignedEvent(
                        **asdict(event.default_dict),
                        assignee=event.payload["assignee"],
                        expect_completed_at=event.payload["expect_completed_at"],
                    )
                )
            case WorkOrderImageUploadedEvent.__name__:
                self._when_work_order_image_uploaded(
                    WorkOrderImageUploadedEvent(
                        **asdict(event.default_dict), image_id=event.payload["image_id"]
                    )
                )
            case WorkOrderStartedEvent.__name__:
                self._when_work_order_started(
                    WorkOrderStartedEvent(
                        **asdict(event.default_dict), remark=event.payload["remark"]
                    )
                )
            case WorkOrderCompletedEvent.__name__:
                self._when_work_order_completed(
                    WorkOrderCompletedEvent(
                        **asdict(event.default_dict), remark=event.payload["remark"]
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
        self.status = (
            WorkOrderStatus.scheduled
            if event.dispatch_at > datetime.now()
            else WorkOrderStatus.pending
        )
        self.info = WorkOrderInfo(info=event.info, remark=event.remark)
        self.process_life_cycle = ProcessLifeCycle(dispatch_at=event.dispatch_at)
        self.maintain_rule_id = event.maintain_rule_id

    def _when_work_order_assigned(self, event: WorkOrderAssignedEvent):
        self.assignee = event.assignee
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_at=self.process_life_cycle.dispatch_at,
            expect_completed_at=event.expect_completed_at,
        )

    def _when_work_order_image_uploaded(self, event: WorkOrderImageUploadedEvent):
        self.pictures.append(event.image_id)

    def _when_work_order_started(self, event: WorkOrderStartedEvent):
        self.status = WorkOrderStatus.in_progress
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_at=self.process_life_cycle.dispatch_at,
            started_at=event.occurred_on,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)

    def _when_work_order_completed(self, event: WorkOrderCompletedEvent):
        self.status = WorkOrderStatus.completed
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_at=self.process_life_cycle.dispatch_at,
            started_at=self.process_life_cycle.started_at,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
            completed_at=event.occurred_on,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)

    def _when_work_order_cancelled(self, event: WorkOrderCancelledEvent):
        self.status = WorkOrderStatus.cancelled
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_at=self.process_life_cycle.dispatch_at,
            started_at=self.process_life_cycle.started_at,
            expect_completed_at=self.process_life_cycle.expect_completed_at,
            completed_at=self.process_life_cycle.completed_at,
            cancelled_at=event.occurred_on,
            cancelled_message=event.message,
        )
