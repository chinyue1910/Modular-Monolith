from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetUserQuery(Query[UserDto]):
    user_id: GenericUUID = field(metadata={"description": "The ID of the user to retrieve"})


@identity_module.add_query_handler(GetUserQuery)
async def get_user(
    query: GetUserQuery,
    oauth2_provider: OAuth2Provider,
    user_assembler: UserAssembler,
    access_policy_service: AccessPolicyService,
) -> UserDto:
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=query.user_id, current_user_id=current_user.id
    )

    return await user_assembler.to_dto(user)
