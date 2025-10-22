from dataclasses import dataclass, asdict

from src.modules.authentication.application import authentication_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.application.providers import OAuth2Provider

from ...domain.repositories import UserRepository
from ...domain.services import AccessPolicyService
from ..dtos import UserDto


@dataclass
class GetDescendantsQuery(Query[list[UserDto]]):
    user_id: GenericUUID


@authentication_module.handler(GetDescendantsQuery)
async def ge_descendants(
    query: GetDescendantsQuery,
    pagination: PaginationQuery | None,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[UserDto] | tuple[int, list[UserDto]]:
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=query.user_id, current_user_id=current_user.id
    )

    if pagination is None:
        descendants = await user_repository.get_descendants(user.id)
        return [UserDto(**asdict(descendant)) for descendant in descendants]

    total, paginated_descendants = await user_repository.get_descendants(
        user.id, page=pagination.page, size=pagination.size
    )
    return total, [UserDto(**asdict(descendant)) for descendant in paginated_descendants]
