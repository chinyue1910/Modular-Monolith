from dataclasses import dataclass, field
from datetime import datetime
from collections.abc import Sequence

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryType
from .depository_inventory import DepositoryInventory
from ..rules import OnlyPendingInventoryCanBeUpdatedRule


@dataclass(kw_only=True)
class Inventory(AggregateRoot):
    inventory_time: datetime = field(metadata={"description": "預計盤點時間"})
    inventory_type: InventoryType = field(metadata={"description": "盤點類型"})
    inventor_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    inventory_rule_id: GenericUUID = field(metadata={"description": "盤點規則ID"})
    depository_inventories: Sequence[DepositoryInventory] = field(
        default_factory=tuple, metadata={"description": "存放位置"}
    )

    @property
    def is_processing(self) -> bool:
        return any(
            inventory_record.completed_at is not None
            for depository_inventory in self.depository_inventories
            for inventory_record in depository_inventory.inventory_records
        )

    @property
    def is_completed(self) -> bool:
        return all(
            inventory_record.completed_at is not None
            for depository_inventory in self.depository_inventories
            for inventory_record in depository_inventory.inventory_records
        )

    @staticmethod
    def create(
        inventory_time: datetime,
        inventory_type: InventoryType,
        inventor_id: GenericUUID,
        depository_inventories: Sequence[DepositoryInventory],
        inventory_rule_id: GenericUUID,
    ) -> "Inventory":
        return Inventory(
            inventory_time=inventory_time,
            inventory_type=inventory_type,
            inventor_id=inventor_id,
            depository_inventories=tuple(depository_inventories),
            inventory_rule_id=inventory_rule_id,
        )

    def update(
        self,
        inventory_time: datetime,
        inventor_id: GenericUUID,
        depository_inventories: Sequence[DepositoryInventory],
    ) -> None:
        self.check_rule(OnlyPendingInventoryCanBeUpdatedRule(inventory=self))

        if self.inventory_type == InventoryType.routine:
            self.inventory_time = inventory_time

        self.inventor_id = inventor_id
        self.depository_inventories = tuple(depository_inventories)
