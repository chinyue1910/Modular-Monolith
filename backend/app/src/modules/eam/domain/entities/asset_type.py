from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class AssetType(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "資產類別名稱"})
