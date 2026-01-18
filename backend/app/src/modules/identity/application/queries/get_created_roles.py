from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import RoleRepository
from ..assemblers import RoleAssembler
from ..dtos import RoleDto


@dataclass
class GetCreatedRolesQuery(Query[list[RoleDto]]):
    user_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the user whose created roles to retrieve"}
    )


@identity_module.register_handler(GetCreatedRolesQuery)
async def get_created_roles(
    query: GetCreatedRolesQuery,
    pagination: PaginationQuery | None,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
    current_user: CurrentUser,
) -> list[RoleDto] | tuple[int, list[RoleDto]]:
    if pagination is None:
        created_roles = await role_repository.get_by_creator_id(query.user_id or current_user.id)
        return [await role_assembler.to_dto(created_role) for created_role in created_roles]

    total, paginated_created_roles = await role_repository.get_by_creator_id(
        query.user_id or current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [
        await role_assembler.to_dto(created_role) for created_role in paginated_created_roles
    ]
