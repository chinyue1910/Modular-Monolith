from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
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
    user_assembler: UserAssembler,
    access_policy_service: AccessPolicyService,
) -> UserDto:
    assert query.trigger_by_id is not None

    user = await access_policy_service.can_access_user(
        user_id=query.user_id, current_user_id=query.trigger_by_id
    )

    return await user_assembler.to_dto(user)
