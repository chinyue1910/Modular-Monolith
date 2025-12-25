from dataclasses import dataclass

from src.modules.identity.application import identity_module
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import UserRepository
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetDescendantsQuery(Query[list[UserDto]]): ...


@identity_module.add_query_handler(GetDescendantsQuery)
async def get_descendants(
    query: GetDescendantsQuery,
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    user_assembler: UserAssembler,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    assert query.trigger_by_id is not None

    if pagination is None:
        descendants = await user_repository.get_descendants(query.trigger_by_id)
        return [await user_assembler.to_dto(descendant) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        query.trigger_by_id, page=pagination.page, size=pagination.size
    )
    return total, [await user_assembler.to_dto(descendant) for descendant in paginated_descendants]
