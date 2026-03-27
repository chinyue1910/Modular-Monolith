from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryRecordStatus
from .depository import Depository


@dataclass(kw_only=True)
class InventoryRecord(Entity):
    inventory_id: GenericUUID = field(metadata={"description": "盤點單ID"})
    completed_at: datetime | None = field(default=None, metadata={"description": "完成時間"})
    status: InventoryRecordStatus = field(metadata={"description": "狀態"})
    stocktaker_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    depository: Depository = field(metadata={"description": "存放位置"})
