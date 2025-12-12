from dataclasses import dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.identity.application import identity_module
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import UserRepository
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetDescendantsQuery(Query[list[UserDto]]): ...


@identity_module.add_query_handler(GetDescendantsQuery)
async def get_descendants(
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
    user_assembler: UserAssembler,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        descendants = await user_repository.get_descendants(current_user.id)
        return [await user_assembler.to_dto(descendant) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [await user_assembler.to_dto(descendant) for descendant in paginated_descendants]
