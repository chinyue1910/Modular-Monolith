from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import RoleScope
from .plant import Plant
from .scada import Scada


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str = field(metadata={"description": "角色名稱"})
    active: bool = field(metadata={"description": "角色是否啟用"})
    created_by_id: GenericUUID | None = field(
        default=None, metadata={"description": "創建角色的使用者ID"}
    )
    scope: RoleScope = field(metadata={"description": "角色權限範圍"})

    def change_name(self, new_name: str) -> None:
        self.name = new_name

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def assign_scope(
        self,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
    ) -> None:
        self.scope = RoleScope(
            permissions=list(set(permissions)),
            plants=[Plant(id=plant_id) for plant_id in set(plant_ids)],
            scadas=[Scada(id=scada_id) for scada_id in set(scada_ids)],
        )

    def has_permission(self, permission: str) -> bool:
        return permission in self.scope.permissions

    @staticmethod
    def create(
        name: str,
        active: bool,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
    ) -> "Role":
        return Role(
            name=name,
            active=active,
            scope=RoleScope(
                permissions=permissions,
                plants=[Plant(id=plant_id) for plant_id in plant_ids],
                scadas=[Scada(id=scada_id) for scada_id in scada_ids],
            ),
        )
