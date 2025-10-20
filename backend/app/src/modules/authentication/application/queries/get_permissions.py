from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.domain.registries import PermissionRegistry
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository
from ...domain.services import UserHierarchyService
from ..assemblers import PermissionAssembler
from ..dtos import PermissionDto
from ..providers import CurrentUserProvider


@dataclass
class GetPermissionsQuery(Query[list[PermissionDto]]):
    user_id: GenericUUID


@authentication_module.handler(GetPermissionsQuery)
async def get_permissions(
    query: GetPermissionsQuery,
    role_repository: RoleRepository,
    permission_assembler: PermissionAssembler,
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
) -> list[PermissionDto]:
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=query.user_id, current_user_id=current_user.id
    )
    roles = await role_repository.get_by_user_id(user.id)
    permissions = {
        module_item_permission_name: PermissionRegistry.get_by_module_item_permission_name(
            module_item_permission_name
        )
        for role in roles
        for module_item_permission_name in role.module_item_permission_names
    }.values()
    return [
        permission_assembler.to_dto(permission)
        for permission in permissions
        if permission is not None
    ]
