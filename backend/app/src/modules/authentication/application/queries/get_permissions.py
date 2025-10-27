from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.registries import PermissionRegistry

from ...domain.repositories import RoleRepository
from ..assemblers import PermissionAssembler
from ..dtos import PermissionDto


@dataclass
class GetPermissionsQuery(Query[list[PermissionDto]]): ...


@authentication_module.handler(GetPermissionsQuery)
async def get_permissions(
    role_repository: RoleRepository,
    permission_assembler: PermissionAssembler,
    oauth2_provider: OAuth2Provider,
) -> list[PermissionDto]:
    current_user = await oauth2_provider.get_current_user()
    roles = await role_repository.get_by_user_id(current_user.id)
    permissions = {
        module_item_permission_name: PermissionRegistry.get_by_module_item_permission_name(
            module_item_permission_name
        )
        for role in roles
        for module_item_permission_name in role.module_item_permission_names
    }.values()
    return [
        await permission_assembler.to_dto(permission)
        for permission in permissions
        if permission is not None
    ]
