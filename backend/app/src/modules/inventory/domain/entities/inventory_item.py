from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryItemStatus
from .inventory_item_type import InventoryItemType
from .depository import Depository


@dataclass(kw_only=True)
class InventoryItem(AggregateRoot):
    code: str = field(metadata={"description": "原始編號"})
    name: str = field(metadata={"description": "名稱"})
    inventory_item_type: InventoryItemType = field(metadata={"description": "盤點物類別"})
    status: InventoryItemStatus = field(
        default=InventoryItemStatus.general, metadata={"description": "狀態"}
    )
    depository: Depository = field(metadata={"description": "存放位置"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})
