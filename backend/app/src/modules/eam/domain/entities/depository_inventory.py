from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import AssetInventoryRecord, InventoryRecord, MaterialInventoryRecord
from .depository import Depository


@dataclass(kw_only=True)
class DepositoryInventory(Entity):
    depository: Depository = field(metadata={"description": "倉庫"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    inventory_records: Sequence[InventoryRecord] = field(
        default_factory=tuple, metadata={"description": "盤點結果"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳元數據"}
    )

    @staticmethod
    def create(
        depository_id: GenericUUID,
        asset_ids: list[GenericUUID],
        material_ids: list[GenericUUID],
    ) -> "DepositoryInventory":
        return DepositoryInventory(
            depository=Depository(id=depository_id),
            inventory_records=[AssetInventoryRecord(asset_id=asset_id) for asset_id in asset_ids]
            + [MaterialInventoryRecord(material_id=material_id) for material_id in material_ids],
        )

    def update(self, records: dict[GenericUUID, bool], remark: str | None) -> None:
        inventory_records = list(self.inventory_records)
        for index, record in enumerate(inventory_records):
            if isinstance(record, AssetInventoryRecord) and record.asset_id in records:
                inventory_records[index] = AssetInventoryRecord(
                    asset_id=record.asset_id,
                    completed_at=datetime.now() if records[record.asset_id] else None,
                )
            elif isinstance(record, MaterialInventoryRecord) and record.material_id in records:
                inventory_records[index] = MaterialInventoryRecord(
                    material_id=record.material_id,
                    completed_at=datetime.now() if records[record.material_id] else None,
                )
        self.inventory_records = tuple(inventory_records)
        self.remark = remark

    @property
    def asset_inventory_records(self) -> list[AssetInventoryRecord]:
        return [
            record for record in self.inventory_records if isinstance(record, AssetInventoryRecord)
        ]

    @property
    def material_inventory_records(self) -> list[MaterialInventoryRecord]:
        return [
            record
            for record in self.inventory_records
            if isinstance(record, MaterialInventoryRecord)
        ]
