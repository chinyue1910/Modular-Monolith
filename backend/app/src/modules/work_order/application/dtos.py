from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID
from ..domain.value_objects import WorkOrderType, WorkOrderStatus


@dataclass(kw_only=True)
class WorkOrderDto:
    id: GenericUUID
    type: WorkOrderType
    status: WorkOrderStatus
    title: str
    device_name: str | None = None
    plant_name: str | None = None
    assignee_name: str | None = None
    dispatch_time: datetime
    expect_completed_time: datetime | None = None
    created_at: datetime
    updated_at: datetime
    approved_time: datetime | None = None
    completed_time: datetime | None = None
    cancelled_time: datetime | None = None
    creator: str | None = None
    is_overdue: bool = False
    remark: str | None = None
