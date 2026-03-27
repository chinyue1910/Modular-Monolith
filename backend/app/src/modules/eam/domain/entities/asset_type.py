from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class AssetType(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "資產類別名稱"})

    @staticmethod
    def create(name: str) -> "AssetType":
        return AssetType(name=name)

    def update(self, name: str) -> None:
        self.name = name
