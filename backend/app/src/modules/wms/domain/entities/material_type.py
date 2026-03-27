from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class MaterialType(AggregateRoot):
    name: str = field(metadata={"description": "物料類別名稱"})
    sku: str = field(metadata={"description": "庫存單位"})
    is_decimal: bool = field(default=False, metadata={"description": "是否可為小數"})
