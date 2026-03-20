from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from src.seedwork.domain.value_objects import ValueObject


class AssetStatus(StrEnum):
    general = "general"
    transferring = "transferring"
    waiting_for_binding = "waiting_for_binding"
    scrapped = "scrapped"
    saled = "saled"


@dataclass(kw_only=True, frozen=True)
class Geolocation(ValueObject):
    longitude: float | None = field(default=None, metadata={"description": "Longitude"})
    latitude: float | None = field(default=None, metadata={"description": "Latitude"})

    def __post_init__(self):
        if self.longitude is not None and not (-180 <= self.longitude <= 180):
            raise ValueError("Longitude must be between -180 and 180.")
        if self.latitude is not None and not (-90 <= self.latitude <= 90):
            raise ValueError("Latitude must be between -90 and 90.")


@dataclass(kw_only=True, frozen=True)
class Specification(ValueObject):
    vendor: str | None = field(default=None, metadata={"description": "供應商"})
    model: str | None = field(default=None, metadata={"description": "型號"})
    serial_number: str | None = field(default=None, metadata={"description": "序號"})


@dataclass(kw_only=True, frozen=True)
class FinancialInfo(ValueObject):
    manufactured_date: datetime | None = field(default=None, metadata={"description": "製造日期"})
    purchase_date: datetime | None = field(default=None, metadata={"description": "購買日期"})
    purchase_price: float | None = field(default=None, metadata={"description": "購買價格"})
    useful_life: int | None = field(default=None, metadata={"description": "使用年限"})


@dataclass(kw_only=True, frozen=True)
class InventoryLevel(ValueObject):
    quantity: Decimal = field(default=Decimal(0), metadata={"description": "數量"})
    safety_stock: Decimal = field(default=Decimal(0), metadata={"description": "安全庫存"})
    is_low_stock: bool = field(init=False, metadata={"description": "是否低於安全庫存"})

    def __post_init__(self):
        object.__setattr__(self, "is_low_stock", self.quantity < self.safety_stock)
