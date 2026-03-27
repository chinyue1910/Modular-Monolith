from dataclasses import dataclass, field
from decimal import Decimal
from abc import ABC
from typing import Literal

from src.seedwork.domain.value_objects import ValueObject, GenericUUID


@dataclass(kw_only=True, frozen=True)
class InventoryLevel(ValueObject):
    quantity: Decimal = field(default=Decimal(0), metadata={"description": "數量"})
    safety_stock: Decimal = field(default=Decimal(0), metadata={"description": "安全庫存"})
    is_low_stock: bool = field(init=False, metadata={"description": "是否低於安全庫存"})

    def __post_init__(self):
        if self.quantity < 0:
            raise ValueError("數量不能為負數")

        object.__setattr__(self, "is_low_stock", self.quantity < self.safety_stock)


@dataclass(kw_only=True, frozen=True)
class MovementRecord(ValueObject, ABC):
    type: Literal["in", "out"] = field(metadata={"description": "類型"})
    material_id: GenericUUID = field(metadata={"description": "料號"})
    quantity: Decimal = field(default=Decimal(0), metadata={"description": "數量"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    def __post_init__(self):
        if self.quantity < 0:
            raise ValueError("數量不能為負數")
