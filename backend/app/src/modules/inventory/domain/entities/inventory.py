from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.domain.exceptions import DomainException
from ..rules import (
    OnlyPendingInventoryCanBeUpdatedRule,
    OnlyRoutineInventoryCanUpdateInventoryTimeRule,
    InventoryAtLeastOneInventoryItemRule,
)
from ..value_objects import InventoryType, InventoryRecordStatus
from .depository_inventory import DepositoryInventory


@dataclass(kw_only=True)
class Inventory(AggregateRoot):
    inventory_time: datetime = field(metadata={"description": "預計盤點時間"})
    inventory_type: InventoryType = field(metadata={"description": "盤點類型"})
    stocktaker_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    inventory_rule_id: GenericUUID = field(metadata={"description": "盤點規則ID"})
    depository_inventories: list[DepositoryInventory] = field(
        default_factory=list, metadata={"description": "倉庫盤點"}
    )

    @property
    def is_processing(self) -> bool:
        return any(
            inventory_record.completed_at is not None
            for depository_inventory in self.depository_inventories
            for inventory_record in depository_inventory.inventory_records
        )

    @staticmethod
    def create(
        inventory_time: datetime,
        inventory_type: InventoryType,
        stocktaker_id: GenericUUID,
        inventory_rule_id: GenericUUID,
        inventory_items: dict[GenericUUID, list[GenericUUID]],
    ) -> "Inventory":
        return Inventory(
            inventory_time=inventory_time,
            inventory_type=inventory_type,
            stocktaker_id=stocktaker_id,
            inventory_rule_id=inventory_rule_id,
            depository_inventories=[
                DepositoryInventory.create(depository_id, inventory_item_ids)
                for depository_id, inventory_item_ids in inventory_items.items()
            ],
        )

    def update(
        self,
        inventory_time: datetime | None,
        stocktaker_id: GenericUUID,
        inventory_items: dict[GenericUUID, list[GenericUUID]],
    ) -> None:
        self.check_rule(OnlyPendingInventoryCanBeUpdatedRule(inventory=self))
        self.stocktaker_id = stocktaker_id

        self.check_rule(
            OnlyRoutineInventoryCanUpdateInventoryTimeRule(
                inventory=self, inventory_time=inventory_time
            )
        )
        if inventory_time is not None:
            self.inventory_time = inventory_time

        self.check_rule(InventoryAtLeastOneInventoryItemRule(inventory_items=inventory_items))
        self.depository_inventories = [
            DepositoryInventory.create(depository_id, inventory_item_ids)
            for depository_id, inventory_item_ids in inventory_items.items()
        ]

    def inventory_depository(
        self,
        depository_id: GenericUUID,
        inventory_items: dict[GenericUUID, InventoryRecordStatus],
        remark: str | None,
    ) -> None:
        depository_inventory = next(
            (
                depository_inventory
                for depository_inventory in self.depository_inventories
                if depository_inventory.id == depository_id
            ),
            None,
        )
        if depository_inventory is None:
            raise DomainException("Depository not found")

        depository_inventory.inventory(inventory_items, remark)
