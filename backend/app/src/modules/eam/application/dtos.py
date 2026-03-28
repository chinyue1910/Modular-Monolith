from dataclasses import dataclass
from datetime import date, datetime

from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_objects import AssetStatus, InventoryRecordStatus


@dataclass(kw_only=True)
class AssetTypeDto:
    id: GenericUUID
    name: str | None


@dataclass(kw_only=True)
class DepositoryDto:
    id: GenericUUID
    name: str | None


@dataclass(kw_only=True)
class AssetDto:
    id: GenericUUID
    name: str | None
    code: str
    plant_name: str
    depository: DepositoryDto
    custodian_name: str
    asset_type: AssetTypeDto
    vendor: str | None
    model: str | None
    manufactured_date: date | None
    useful_life: int
    purchase_date: date | None
    purchase_price: float | None
    longitude: float | None
    latitude: float | None
    serial_number: str | None
    remark: str | None
    picture_ids: list[GenericUUID]
    status: AssetStatus


@dataclass(kw_only=True)
class CustodianDto:
    id: GenericUUID
    name: str | None


@dataclass(kw_only=True)
class AssetSoldDto:
    id: GenericUUID
    name: str
    sale_date: date
    buyer: str
    price: float
    reason: str


@dataclass(kw_only=True)
class AssetScrappedDto:
    id: GenericUUID
    name: str
    scrap_date: date
    reason: str
    scrapper: str | None


@dataclass(kw_only=True)
class AssetInventoryDto:
    id: GenericUUID
    name: str
    inventory_id: GenericUUID
    status: InventoryRecordStatus
    completed_at: datetime | None
    stocktaker: str | None
    depository: str | None


@dataclass(kw_only=True)
class AssetTransferredDto:
    id: GenericUUID
    code: str
    name: str
    original_custodian: str | None
    new_custodian: str | None
    begin_at: datetime
    completed_at: datetime
