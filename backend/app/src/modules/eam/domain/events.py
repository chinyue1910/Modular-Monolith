from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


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
class AssetDeletedEvent(DomainEvent): ...
