from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.identity.application import identity_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository
from ..assemblers import RoleAssembler
from ..dtos import RoleDto


@dataclass
class GetCreatedRolesQuery(Query[list[RoleDto]]):
    user_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the user whose created roles to retrieve"}
    )


@identity_module.add_query_handler(GetCreatedRolesQuery)
async def get_created_roles(
    query: GetCreatedRolesQuery,
    pagination: PaginationQuery | None,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
    oauth2_provider: OAuth2Provider,
) -> list[RoleDto] | tuple[int, list[RoleDto]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        created_roles = await role_repository.get_by_creator_id(query.user_id or current_user.id)
        return [await role_assembler.to_dto(created_role) for created_role in created_roles]

    total, paginated_created_roles = await role_repository.get_by_creator_id(
        query.user_id or current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [
        await role_assembler.to_dto(created_role) for created_role in paginated_created_roles
    ]
