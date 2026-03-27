from dataclasses import dataclass, field
from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class User(AggregateRoot):
    name: str = field(metadata={"description": "用戶名稱"})
    permissions: list[str] = field(
        default_factory=list, repr=False, metadata={"description": "權限列表"}
    )

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions
