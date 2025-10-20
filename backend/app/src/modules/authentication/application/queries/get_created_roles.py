from dataclasses import dataclass

from src.modules.shared.application.queries import PaginationQuery
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.queries import Query

from ...domain.repositories import RoleRepository
from ..assemblers import RoleAssembler
from ..dtos import RoleDto


@dataclass
class GetCreatedRolesQuery(Query[list[RoleDto]]):
    current_user_id: UserId


async def get_created_roles(
    query: GetCreatedRolesQuery,
    pagination: PaginationQuery | None,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
) -> list[RoleDto] | tuple[int, list[RoleDto]]:
    if pagination is None:
        roles = await role_repository.get_by_creator_id(query.current_user_id)
        return [await role_assembler.to_dto(role) for role in roles]

    total, paginated_roles = await role_repository.get_by_creator_id(
        query.current_user_id, page=pagination.page, size=pagination.size
    )
    return total, [await role_assembler.to_dto(role) for role in paginated_roles]
