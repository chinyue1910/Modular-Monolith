from dataclasses import dataclass


from src.modules.shared.application.queries import PaginationQuery
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetUserDescendantsQuery(Query[list[UserDto]]):
    user_id: UserId
    current_user_id: UserId



async def ge_user_descendants(
    query: GetUserDescendantsQuery,
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    user_assembler: UserAssembler,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    descendants = await user_repository.get_descendants(query.current_user_id)
    if not any(descendant.id == query.user_id for descendant in descendants):
        raise ApplicationException(message="無權限查看該使用者的資訊", status_code=403)

    if pagination is None:
        descendants = await user_repository.get_descendants(query.user_id)
        return [user_assembler.to_dto(descendant) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        entity_id=query.user_id, page=pagination.page, size=pagination.size
    )
    return total, [await user_assembler.to_dto(descendant) for descendant in paginated_descendants]
