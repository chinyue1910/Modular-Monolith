from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import UserHierarchyService
from ..assemblers import UserAssembler
from ..dtos import UserDto
from ..providers import CurrentUserProvider


@dataclass
class GetUserQuery(Query[UserDto]):
    user_id: GenericUUID


@authentication_module.handler(GetUserQuery)
async def get_user(
    query: GetUserQuery,
    user_assembler: UserAssembler,
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
) -> UserDto:
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=query.user_id, current_user_id=current_user.id
    )

    return await user_assembler.to_dto(user)
