from dataclasses import dataclass, field
from datetime import date, datetime, time

from dateutil.relativedelta import relativedelta

from src.modules.shared.domain.value_objects import Money
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import InventoryType


@dataclass(kw_only=True)
class InventoryRuleCreatedEvent(DomainEvent):
    inventory_type: InventoryType = field(metadata={"description": "盤點類型"})
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    inventor_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    interval: relativedelta = field(metadata={"description": "間隔"})
    inventory_time: time = field(metadata={"description": "盤點時間"})
    asset_ids: list[GenericUUID] = field(metadata={"description": "資產ID列表"})
    material_ids: list[GenericUUID] = field(metadata={"description": "物料ID列表"})


@dataclass(kw_only=True)
class InventoryRuleUpdatedEvent(DomainEvent):
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    inventor_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    interval: relativedelta = field(metadata={"description": "間隔"})
    inventory_time: time = field(metadata={"description": "盤點時間"})
    asset_ids: list[GenericUUID] = field(metadata={"description": "資產ID列表"})
    material_ids: list[GenericUUID] = field(metadata={"description": "物料ID列表"})


@dataclass(kw_only=True)
class AssetCreatedEvent(DomainEvent):
    asset_uid: str = field(metadata={"description": "資產編號"})
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別ID"})
    name: str = field(metadata={"description": "名稱"})
    custodian_id: GenericUUID = field(metadata={"description": "保管人ID"})
    depository_id: GenericUUID = field(metadata={"description": "存放位置ID"})
    useful_life: int = field(metadata={"description": "使用年限"})
    vendor: str | None = field(default=None, metadata={"description": "製造商"})
    model: str | None = field(default=None, metadata={"description": "型號"})
    serial_number: str | None = field(default=None, metadata={"description": "序號"})
    manufactured_date: datetime | None = field(default=None, metadata={"description": "製造日期"})
    purchase_date: datetime | None = field(default=None, metadata={"description": "購買日期"})
    purchase_price: float | None = field(default=None, metadata={"description": "購買價格"})
    longitude: float | None = field(default=None, metadata={"description": "經度"})
    latitude: float | None = field(default=None, metadata={"description": "緯度"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})


@dataclass(kw_only=True)
class AssetUpdatedEvent(DomainEvent):
    asset_uid: str = field(metadata={"description": "資產編號"})
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別ID"})
    name: str = field(metadata={"description": "名稱"})
    depository_id: GenericUUID = field(metadata={"description": "存放位置ID"})
    useful_life: int = field(metadata={"description": "使用年限"})
    vendor: str | None = field(default=None, metadata={"description": "製造商"})
    model: str | None = field(default=None, metadata={"description": "型號"})
    serial_number: str | None = field(default=None, metadata={"description": "序號"})
    manufactured_date: datetime | None = field(default=None, metadata={"description": "製造日期"})
    purchase_date: datetime | None = field(default=None, metadata={"description": "購買日期"})
    purchase_price: float | None = field(default=None, metadata={"description": "購買價格"})
    longitude: float | None = field(default=None, metadata={"description": "經度"})
    latitude: float | None = field(default=None, metadata={"description": "緯度"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})


@dataclass(kw_only=True)
class AssetTransferredEvent(DomainEvent):
    original_custodian_id: GenericUUID = field(metadata={"description": "原始保管人ID"})
    new_custodian_id: GenericUUID = field(metadata={"description": "新保管人ID"})


@dataclass(kw_only=True)
class AssetTransferAcceptedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class AssetTransferRejectedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class AssetDeletedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class AssetSoldEvent(DomainEvent):
    reason: str = field(metadata={"description": "出售原因"})
    price: Money = field(metadata={"description": "出售價格"})
    date: "date" = field(metadata={"description": "出售日期"})
    buyer: str = field(metadata={"description": "購買者"})


@dataclass(kw_only=True)
class AssetScrappedEvent(DomainEvent): ...
