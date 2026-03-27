from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import UserRepository
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetDescendantsQuery(Query[list[UserDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區ID"})


@identity_module.register_handler(GetDescendantsQuery)
async def get_descendants(
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    user_assembler: UserAssembler,
    current_user: CurrentUser,
    query: GetDescendantsQuery,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    if pagination is None:
        descendants = await user_repository.get_descendants(current_user.id, query.plant_id)
        return [await user_assembler.to_dto(descendant) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        current_user.id, query.plant_id, page=pagination.page, size=pagination.size
    )
    return total, [await user_assembler.to_dto(descendant) for descendant in paginated_descendants]
