from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.events import DomainEventSource
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import WorkOrderType


@dataclass(kw_only=True)
class WorkOrderCreatedEvent(DomainEventSource):
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    title: str = field(metadata={"description": "工單標題"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    dispatch_time: datetime = field(
        default_factory=datetime.now, metadata={"description": "派工時間"}
    )
