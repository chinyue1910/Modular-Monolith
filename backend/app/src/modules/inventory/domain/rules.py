from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import InventoryType

if TYPE_CHECKING:
    from .entities import Inventory


@dataclass(kw_only=True)
class OnlyPendingInventoryCanBeUpdatedRule(BusinessRule):
    _message: str = "僅有未處理的盤點能被更新"

    inventory: "Inventory" = field(metadata={"description": "The inventory to check"})

    @override
    def is_broken(self) -> bool:
        return self.inventory.is_processing


@dataclass(kw_only=True)
class OnlyRoutineInventoryCanUpdateInventoryTimeRule(BusinessRule):
    _message: str = "只有定期盤點可以更新盤點時間"

    inventory: "Inventory" = field(metadata={"description": "The inventory to check"})
    inventory_time: datetime | None = field(metadata={"description": "The inventory time to check"})

    @override
    def is_broken(self) -> bool:
        if self.inventory_time is None:
            return False
        return self.inventory.inventory_type != InventoryType.routine


@dataclass(kw_only=True)
class InventoryAtLeastOneInventoryItemRule(BusinessRule):
    _message: str = "盤點至少要有一個盤點項目"

    inventory_items: dict[GenericUUID, list[GenericUUID]] = field(
        metadata={"description": "The inventory items to check"}
    )

    @override
    def is_broken(self) -> bool:
        return len(self.inventory_items) == 0
