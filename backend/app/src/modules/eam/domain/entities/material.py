from dataclasses import dataclass, field
from typing import final, override

from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent

from .material_type import MaterialType
from ..value_objects import InventoryLevel


@final
@dataclass(kw_only=True)
class Material(EventSourced):
    material_uid: str = field(metadata={"description": "料號"})
    name: str = field(metadata={"description": "名稱"})
    material_type: MaterialType = field(metadata={"description": "類別"})
    inventory_level: InventoryLevel = field(
        default_factory=InventoryLevel, metadata={"description": "庫存"}
    )
    specification: str | None = field(default=None, metadata={"description": "規格"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    @override
    def apply(self, event: DomainEvent) -> None:
        pass
