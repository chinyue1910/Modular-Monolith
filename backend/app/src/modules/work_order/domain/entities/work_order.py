from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import final, override

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEventSource
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    WorkOrderAssignedEvent,
    WorkOrderClosedEvent,
    WorkOrderCompletedEvent,
    WorkOrderCreatedEvent,
    WorkOrderImageUploadedEvent,
    WorkOrderStartedEvent,
)
from ..rules import (
    OnlyInProgresWorkOrderCanBeCancelledRule,
    OnlyInProgresWorkOrderCanBeCompletedRule,
    UndispatchedWorkOrderCannotBeModifiedRule,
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
    status: WorkOrderStatus = field(
        default=WorkOrderStatus.pending, metadata={"description": "工單狀態"}
    )
    info: WorkOrderInfo = field(metadata={"description": "工單資訊"})
    process_life_cycle: ProcessLifeCycle = field(metadata={"description": "工單進度"})
    assignee: str | None = field(default=None, metadata={"description": "受派人"})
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
            self.process_life_cycle.expect_completed_time is not None
            and datetime.now() > self.process_life_cycle.expect_completed_time
        )

    @staticmethod
    def create(
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        info: str,
        dispatch_time: datetime,
        remark: str | None = None,
    ) -> "WorkOrder":
        work_order = WorkOrder(
            id=GenericUUID.next_id(),
            type=work_order_type,
            device=Device(id=device_id),
            info=WorkOrderInfo(info=info, remark=remark),
            process_life_cycle=ProcessLifeCycle(dispatch_time=dispatch_time),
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
            dispatch_time=dispatch_time,
        )
        work_order.register_event(event)
        work_order.apply(event)

        return work_order

    def assign(
        self,
        assignee: str | None,
        expect_completed_time: datetime | None,
        remark: str | None = None,
    ):
        self.check_rule(
            UndispatchedWorkOrderCannotBeModifiedRule(
                dispatched_time=self.process_life_cycle.dispatch_time, status=self.status
            )
        )
        event = WorkOrderAssignedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderAssignedEvent.__name__,
            version=self._version + 1,
            assignee=assignee,
            expect_completed_time=expect_completed_time,
            remark=remark,
        )
        self.register_event(event)
        self.apply(event)

    def upload_image(self, image_id: GenericUUID) -> None:
        self.check_rule(
            UndispatchedWorkOrderCannotBeModifiedRule(
                dispatched_time=self.process_life_cycle.dispatch_time, status=self.status
            )
        )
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
        self.check_rule(
            UndispatchedWorkOrderCannotBeModifiedRule(
                dispatched_time=self.process_life_cycle.dispatch_time, status=self.status
            )
        )
        self.check_rule(
            WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule(
                assignee=self.assignee,
                expect_completed_time=self.process_life_cycle.expect_completed_time,
            )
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

    def cancel(self, remark: str | None = None):
        self.check_rule(OnlyInProgresWorkOrderCanBeCancelledRule(work_order=self))

        event = WorkOrderClosedEvent(
            aggregate_id=self.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderClosedEvent.__name__,
            version=self._version + 1,
            remark=remark,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEventSource):
        match event.event_type:
            case WorkOrderCreatedEvent.__name__:
                self._when_work_order_created(
                    WorkOrderCreatedEvent(
                        **asdict(event.default_dict),
                        work_order_type=event.payload["work_order_type"],
                        device_id=event.payload["device_id"],
                        info=event.payload["info"],
                        remark=event.payload["remark"],
                        dispatch_time=event.payload["dispatch_time"],
                    )
                )
            case WorkOrderAssignedEvent.__name__:
                self._when_work_order_assigned(
                    WorkOrderAssignedEvent(
                        **asdict(event.default_dict),
                        assignee=event.payload["assignee"],
                        expect_completed_time=event.payload["expect_completed_time"],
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
            case WorkOrderClosedEvent.__name__:
                self._when_work_order_cancelled(
                    WorkOrderClosedEvent(
                        **asdict(event.default_dict), remark=event.payload["remark"]
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_work_order_created(self, event: WorkOrderCreatedEvent):
        self.type = event.work_order_type
        self.device = Device(id=event.device_id)
        self.info = WorkOrderInfo(info=event.info, remark=event.remark)
        self.process_life_cycle = ProcessLifeCycle(dispatch_time=event.dispatch_time)

    def _when_work_order_assigned(self, event: WorkOrderAssignedEvent):
        self.assignee = event.assignee
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_time=self.process_life_cycle.dispatch_time,
            expect_completed_time=event.expect_completed_time,
        )

    def _when_work_order_image_uploaded(self, event: WorkOrderImageUploadedEvent):
        self.pictures.append(event.image_id)

    def _when_work_order_started(self, event: WorkOrderStartedEvent):
        self.status = WorkOrderStatus.in_progress
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_time=self.process_life_cycle.dispatch_time,
            started_time=event.occurred_on,
            expect_completed_time=self.process_life_cycle.expect_completed_time,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)

    def _when_work_order_completed(self, event: WorkOrderCompletedEvent):
        self.status = WorkOrderStatus.completed
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_time=self.process_life_cycle.dispatch_time,
            started_time=self.process_life_cycle.started_time,
            expect_completed_time=self.process_life_cycle.expect_completed_time,
            completed_time=event.occurred_on,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)

    def _when_work_order_cancelled(self, event: WorkOrderClosedEvent):
        self.status = WorkOrderStatus.cancelled
        self.process_life_cycle = ProcessLifeCycle(
            dispatch_time=self.process_life_cycle.dispatch_time,
            started_time=self.process_life_cycle.started_time,
            expect_completed_time=self.process_life_cycle.expect_completed_time,
            completed_time=self.process_life_cycle.completed_time,
            cancelled_time=event.occurred_on,
        )
        self.info = WorkOrderInfo(info=self.info.info, remark=event.remark)
