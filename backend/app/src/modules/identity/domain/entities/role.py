from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import RoleUpdatedEvent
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
            permissions=permissions,
            plants=[Plant(id=plant_id) for plant_id in plant_ids],
            scadas=[Scada(id=scada_id) for scada_id in scada_ids],
        )
        self.register_event(
            RoleUpdatedEvent(
                aggregate_id=self.id,
                aggregate_type=self.__class__.__name__,
                event_type=RoleUpdatedEvent.__name__,
            )
        )

    def has_permission(self, permission: str) -> bool:
        return permission in self.scope.permissions

    def attach_plant(self, plant_id: GenericUUID) -> None:
        if all(plant.id != plant_id for plant in self.scope.plants):
            self.scope = RoleScope(
                permissions=self.scope.permissions,
                plants=self.scope.plants + [Plant(id=plant_id)],
                scadas=self.scope.scadas,
            )

    def attach_scada(self, scada_id: GenericUUID) -> None:
        if all(scada.id != scada_id for scada in self.scope.scadas):
            self.scope = RoleScope(
                permissions=self.scope.permissions,
                plants=self.scope.plants,
                scadas=self.scope.scadas + [Scada(id=scada_id)],
            )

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
