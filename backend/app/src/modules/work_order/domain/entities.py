from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity, EventSourced, AggregateRoot
from src.seedwork.domain.events import DomainEventSource
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.value_objects import TimestampMetaData

from .events import WorkOrderCreatedEvent
from .value_objects import (
    WorkOrderInfo,
    WorkOrderLifeCycle,
    WorkOrderStatus,
    WorkOrderType,
    MaintainRuleInfo,
    MaintainRuleStatus,
    MaintainRuleLifeCycle,
    RecurrenceRule,
)


@dataclass(kw_only=True)
class Creator(Entity):
    name: str = field(metadata={"description": "建立者姓名"})


@dataclass(kw_only=True)
class Assigner(Entity):
    name: str = field(metadata={"description": "指派人姓名"})


@dataclass(kw_only=True)
class Assignee(Entity):
    name: str = field(metadata={"description": "受派人姓名"})


@dataclass(kw_only=True)
class Device(Entity):
    name: str | None = field(default=None, metadata={"description": "設備名稱"})


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    devices: list[Device] = field(
        default_factory=list, metadata={"description": "案場下的設備列表"}
    )


@dataclass(kw_only=True)
class WorkOrder(EventSourced):
    type: WorkOrderType = field(
        default=WorkOrderType.temporary, metadata={"description": "工單類型"}
    )
    device: Device = field(metadata={"description": "相關設備"})
    status: WorkOrderStatus = field(
        default=WorkOrderStatus.pending, metadata={"description": "工單狀態"}
    )
    info: WorkOrderInfo = field(metadata={"description": "工單資訊"})
    life_cycle: WorkOrderLifeCycle = field(metadata={"description": "工單進度"})
    assigner: Assigner | None = field(default=None, metadata={"description": "指派人"})
    assignee: Assignee | None = field(default=None, metadata={"description": "受派人"})
    creator: Creator | None = field(default=None, repr=False, metadata={"description": "建立者"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )

    @property
    def is_overdue(self) -> bool:
        return (
            self.life_cycle.expect_completed_time is not None
            and datetime.now() > self.life_cycle.expect_completed_time
        )

    @staticmethod
    def create(
        work_order_type: WorkOrderType,
        device_id: GenericUUID,
        title: str,
        dispatch_time: datetime,
        remark: str | None = None,
    ) -> "WorkOrder":
        work_order = WorkOrder(
            id=GenericUUID.next_id(),
            device=Device(id=device_id),
            info=WorkOrderInfo(title=title, remark=remark),
            life_cycle=WorkOrderLifeCycle(dispatch_time=dispatch_time),
        )

        event = WorkOrderCreatedEvent(
            aggregate_id=work_order.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WorkOrderCreatedEvent.__name__,
            version=work_order._version + 1,
            work_order_type=work_order_type,
            device_id=device_id,
            title=title,
            remark=remark,
            dispatch_time=dispatch_time,
        )
        work_order.register_event(event)
        work_order.apply(event)

        return work_order

    def apply(self, event: DomainEventSource):
        match event.event_type:
            case WorkOrderCreatedEvent.__name__:
                self._when_work_order_created(
                    WorkOrderCreatedEvent(
                        id=event.id,
                        aggregate_id=event.aggregate_id,
                        aggregate_type=event.aggregate_type,
                        event_type=event.event_type,
                        version=event.version,
                        occurred_on=event.occurred_on,
                        work_order_type=event.payload["work_order_type"],
                        device_id=event.payload["device_id"],
                        title=event.payload["title"],
                        remark=event.payload["remark"],
                        dispatch_time=event.payload["dispatch_time"],
                    )
                )
            case _:
                pass

        self._version = event.version

    def _when_work_order_created(self, event: WorkOrderCreatedEvent):
        self.type = event.work_order_type
        self.device = Device(id=event.device_id)
        self.status = WorkOrderStatus.pending
        self.info = WorkOrderInfo(title=event.title, remark=event.remark)
        self.life_cycle = WorkOrderLifeCycle(dispatch_time=event.dispatch_time)


class MaintainRule(AggregateRoot):
    device: Device = field(metadata={"description": "相關設備"})
    status: MaintainRuleStatus = field(
        default=MaintainRuleStatus.draft, metadata={"description": "維護規則狀態"}
    )
    info: MaintainRuleInfo = field(metadata={"description": "維護規則資訊"})
    life_cycle: MaintainRuleLifeCycle = field(metadata={"description": "維護規則進度"})
    recurrence_rule: RecurrenceRule = field(metadata={"description": "重複規則"})
