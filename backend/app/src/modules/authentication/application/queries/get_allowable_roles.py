from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository
from ...domain.services import UserHierarchyService
from ..assemblers import RoleAssembler
from ..dtos import RoleDto
from ..providers import CurrentUserProvider


@dataclass
class GetAllowableRolesQuery(Query[list[RoleDto]]):
    user_id: GenericUUID 


@authentication_module.handler(GetAllowableRolesQuery)
async def get_allowable_roles(
    query: GetAllowableRolesQuery,
    pagination: PaginationQuery | None,
    role_repository: RoleRepository,
    role_assembler: RoleAssembler,
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
) -> list[RoleDto] | tuple[int, list[RoleDto]]:
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=query.user_id, current_user_id=current_user.id
    )

    if not user.created_by_id:
        raise ApplicationException("User has no creator, cannot retrieve created roles.")

    if pagination is None:
        roles = await role_repository.get_by_creator_id(user.created_by_id)
        return [await role_assembler.to_dto(role) for role in roles]

    total, paginated_roles = await role_repository.get_by_creator_id(
        user.created_by_id, page=pagination.page, size=pagination.size
    )
    return total, [await role_assembler.to_dto(role) for role in paginated_roles]
