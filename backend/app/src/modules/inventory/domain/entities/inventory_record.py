from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryRecordStatus


@dataclass(kw_only=True)
class InventoryRecord(Entity):
    inventory_item_id: GenericUUID = field(metadata={"description": "盤點物ID"})
    status: InventoryRecordStatus = field(
        default=InventoryRecordStatus.pending, metadata={"description": "狀態"}
    )
    completed_at: datetime | None = field(default=None, metadata={"description": "完成時間"})
    location_changed: bool = field(default=False, metadata={"description": "位置已變更"})

    @staticmethod
    def create(inventory_item_id: GenericUUID) -> "InventoryRecord":
        return InventoryRecord(inventory_item_id=inventory_item_id)

    def mark_status(self, status: InventoryRecordStatus) -> None:
        self.status = status
        self.completed_at = None if status == InventoryRecordStatus.pending else datetime.now()
