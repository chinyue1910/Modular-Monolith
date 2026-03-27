from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class InventoryItemType(Entity):
    name: str | None = field(default=None, metadata={"description": "類別名稱"})
    sku: str | None = field(default=None, metadata={"description": "庫存單位"})
    is_decimal: bool = field(default=False, metadata={"description": "是否可為小數"})
