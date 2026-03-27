from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryRecordStatus
from .depository import Depository
from .inventory_record import InventoryRecord


@dataclass(kw_only=True)
class DepositoryInventory(Entity):
    depository: Depository = field(metadata={"description": "倉庫"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    inventory_records: list[InventoryRecord] = field(
        default_factory=list, metadata={"description": "盤點結果"}
    )

    @staticmethod
    def create(
        depository_id: GenericUUID, inventory_item_ids: list[GenericUUID]
    ) -> "DepositoryInventory":
        return DepositoryInventory(
            depository=Depository(id=depository_id),
            inventory_records=[
                InventoryRecord.create(inventory_item_id)
                for inventory_item_id in inventory_item_ids
            ],
        )

    def inventory(
        self, inventory_items: dict[GenericUUID, InventoryRecordStatus], remark: str | None
    ) -> None:
        for inventory_record in self.inventory_records:
            if inventory_record.id not in inventory_items:
                continue
            inventory_record.mark_status(status=inventory_items[inventory_record.id])
        self.remark = remark
