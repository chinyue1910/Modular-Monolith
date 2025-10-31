from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.registries import PermissionRegistry

from ..assemblers import PermissionAssembler
from ..dtos import PermissionDto
from ..providers import OAuth2Provider


@dataclass
class GetPermissionsQuery(Query[list[PermissionDto]]): ...


@authentication_module.handler(GetPermissionsQuery)
async def get_permissions(
    permission_assembler: PermissionAssembler,
    oauth2_provider: OAuth2Provider,
) -> list[PermissionDto]:
    current_user = await oauth2_provider.get_current_user()
    permissions = {
        permission: PermissionRegistry.get_by_permission(
            permission
        )
        for permission in current_user.permissions
    }.values()
    return [
        await permission_assembler.to_dto(permission)
        for permission in permissions
        if permission is not None
    ]
