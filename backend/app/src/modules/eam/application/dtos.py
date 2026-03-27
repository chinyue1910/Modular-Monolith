from dataclasses import dataclass
from datetime import date

from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_objects import AssetStatus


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
    can_dispose: bool
