from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class Custodian(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "保管人姓名"})
    permissions: list[str] = field(default_factory=list, metadata={"description": "權限"})

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions
