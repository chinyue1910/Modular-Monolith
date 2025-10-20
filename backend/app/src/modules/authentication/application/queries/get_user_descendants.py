from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository
from ...domain.services import UserHierarchyService
from ..assemblers import UserAssembler
from ..dtos import UserDto
from ..providers import CurrentUserProvider


@dataclass
class GetUserDescendantsQuery(Query[list[UserDto]]):
    user_id: GenericUUID


@authentication_module.handler(GetUserDescendantsQuery)
async def ge_user_descendants(
    query: GetUserDescendantsQuery,
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    user_assembler: UserAssembler,
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=query.user_id, current_user_id=current_user.id
    )

    if pagination is None:
        descendants = await user_repository.get_descendants(user.id)
        return [await user_assembler.to_dto(descendant) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        entity_id=user.id, page=pagination.page, size=pagination.size
    )
    return total, [await user_assembler.to_dto(descendant) for descendant in paginated_descendants]
