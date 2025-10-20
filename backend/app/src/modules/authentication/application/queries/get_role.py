from dataclasses import dataclass


from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import RoleRepository
from ..assemblers import RoleAssembler
from ..dtos import RoleDto
from ..providers import CurrentUserProvider


@dataclass
class GetRoleQuery(Query[RoleDto]):
    role_id: GenericUUID


async def get_role(
    query: GetRoleQuery,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
    current_user_provider: CurrentUserProvider,
) -> RoleDto:
    current_user = await current_user_provider.get_current_user()
    role = await role_repository.get_by_id(query.role_id)
    if role is not None and role.created_by_id != current_user.id:
        raise ApplicationException(message="無權限查看該角色資訊", status_code=403)

    return await role_assembler.to_dto(role)
