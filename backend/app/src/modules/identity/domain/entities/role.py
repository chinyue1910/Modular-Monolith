from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import RoleScope
from .plant import Plant
from .scada import Scada


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str = field(metadata={"description": "Role name"})
    active: bool = field(metadata={"description": "Is the role active"})
    created_by_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the user who created the role"}
    )
    scope: RoleScope = field(metadata={"description": "Scope of the role"})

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

    def has_permission(self, permission: str) -> bool:
        return permission in self.scope.permissions

    def attach_plant(self, plant_id: GenericUUID) -> None:
        if all(plant.id != plant_id for plant in self.scope.plants):
            self.scope = RoleScope(
                permissions=self.scope.permissions,
                plants=self.scope.plants + [Plant(id=plant_id)],
                scadas=self.scope.scadas,
            )

    @staticmethod
    def create(
        name: str,
        active: bool,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
        created_by_id: GenericUUID,
    ) -> "Role":
        return Role(
            name=name,
            active=active,
            scope=RoleScope(
                permissions=permissions,
                plants=[Plant(id=plant_id) for plant_id in plant_ids],
                scadas=[Scada(id=scada_id) for scada_id in scada_ids],
            ),
            created_by_id=created_by_id,
        )
