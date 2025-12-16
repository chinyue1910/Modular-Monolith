from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity

from ..value_objects import WorkOrderInfo
from .device import Device


@dataclass(kw_only=True)
class MaintainRuleException(Entity):
    recurrence_at: datetime = field(metadata={"description": "預計派工時間"})
    info: WorkOrderInfo = field(metadata={"description": "工單內容"})
    device: Device = field(metadata={"description": "相關設備"})
    dispatch_at: datetime = field(metadata={"description": "實際派工時間"})
    is_deleted: bool = field(default=False, metadata={"description": "是否已刪除"})
