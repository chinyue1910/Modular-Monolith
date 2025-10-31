from dataclasses import asdict

from src.seedwork.domain.registries import PermissionRegistry

from ...domain.entities import Role
from ...domain.repositories import UserRepository
from ..dtos import PermissionDto, PlantDto, RoleDto, ScadaDto


class RoleAssembler:
    def __init__(self, user_repository: UserRepository):
        self._user_repository = user_repository

    async def to_dto(self, role: Role) -> RoleDto:
        permissions = [
            module_item_permission
            for permission in role.scope.permissions
            if (module_item_permission := PermissionRegistry.get_by_permission(permission))
            is not None
        ]
        creator = (
            await self._user_repository.get_by_id(role.created_by_id)
            if role.created_by_id
            else None
        )

        return RoleDto(
            **asdict(role),
            creator=creator.profile.name if creator else None,
            permissions=[
                PermissionDto(
                    operation_en_name=permission.en_name,
                    operation_zh_name=permission.zh_name,
                    module_item_en_name=permission.module_item.en_name,
                    module_item_zh_name=permission.module_item.zh_name,
                    module_en_name=permission.module_item.module.en_name,
                    module_zh_name=permission.module_item.module.zh_name,
                )
                for permission in permissions
            ],
            plants=[PlantDto(**asdict(plant)) for plant in role.scope.plants],
            scadas=[ScadaDto(**asdict(scada)) for scada in role.scope.scadas],
        )
