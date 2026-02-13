from dataclasses import dataclass, field

from src.modules.work_order.domain.value_objects import WorkOrderStatus
from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class WorkOrder(Entity):
    status: WorkOrderStatus = field(metadata={"description": "工單狀態"})
