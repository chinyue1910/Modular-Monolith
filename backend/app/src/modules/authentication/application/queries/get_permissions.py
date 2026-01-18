from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.registries import PermissionRegistry
from src.seedwork.application.exceptions import NotFoundException
from src.seedwork.domain.value_objects import CurrentUser

from ..assemblers import PermissionAssembler
from ..dtos import PermissionDto
from ...domain.repositories import UserRepository


@dataclass
class GetPermissionsQuery(Query[list[PermissionDto]]): ...


@authentication_module.register_handler(GetPermissionsQuery)
async def get_permissions(
    permission_assembler: PermissionAssembler,
    user_repository: UserRepository,
    current_user: CurrentUser,
) -> list[PermissionDto]:
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    permissions = {
        permission: PermissionRegistry.get_by_permission(permission)
        for permission in user.permissions
    }.values()
    return [
        await permission_assembler.to_dto(permission)
        for permission in permissions
        if permission is not None
    ]
