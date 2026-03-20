from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class AssetType(Entity):
    name: str = field(metadata={"description": "資產類別名稱"})
