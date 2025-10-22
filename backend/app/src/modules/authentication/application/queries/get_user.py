from dataclasses import asdict, dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import UserDto


@dataclass
class GetUserQuery(Query[UserDto]):
    user_id: GenericUUID


@authentication_module.handler(GetUserQuery)
async def get_user(
    query: GetUserQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> UserDto:
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=query.user_id, current_user_id=current_user.id
    )

    return UserDto(**asdict(user))
