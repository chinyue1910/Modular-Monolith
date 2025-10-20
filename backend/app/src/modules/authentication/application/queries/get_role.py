from dataclasses import dataclass


from src.modules.shared.domain.value_objects import RoleId, UserId
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import RoleRepository
from ..assemblers import RoleAssembler
from ..dtos import RoleDto


@dataclass
class GetRoleQuery(Query[RoleDto]):
    role_id: RoleId
    current_user_id: UserId



async def get_role(
    query: GetRoleQuery,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
) -> RoleDto:
    role = await role_repository.get_by_id(query.role_id)
    if role.created_by_id != query.current_user_id:
        raise ApplicationException(message="無權限查看該角色資訊", status_code=403)

    return await role_assembler.to_dto(role)
