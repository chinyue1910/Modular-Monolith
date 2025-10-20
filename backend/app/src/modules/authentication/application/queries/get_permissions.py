from dataclasses import dataclass


from src.modules.shared.domain.registries import PermissionRegistry
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository
from ..assemblers import PermissionAssembler
from ..dtos import PermissionDto


@dataclass
class GetPermissionsQuery(Query[list[PermissionDto]]):
    current_user_id: GenericUUID


async def get_permissions(
    query: GetPermissionsQuery,
    role_repository: RoleRepository,
    permission_assembler: PermissionAssembler,
) -> list[PermissionDto]:
    roles = await role_repository.get_by_user_id(query.current_user_id)
    permissions = {
        module_item_permission_name: PermissionRegistry.get_by_module_item_permission_name(
            module_item_permission_name
        )
        for role in roles
        for module_item_permission_name in role.module_item_permission_names
    }.values()
    return [permission_assembler.to_dto(permission) for permission in permissions]
