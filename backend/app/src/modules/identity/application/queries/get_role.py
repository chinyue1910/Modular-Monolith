from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.identity.application import identity_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import RoleAssembler
from ..dtos import RoleDto


@dataclass
class GetRoleQuery(Query[RoleDto]):
    role_id: GenericUUID = field(metadata={"description": "The ID of the role to retrieve"})


@identity_module.add_query_handler(GetRoleQuery)
async def get_role(
    query: GetRoleQuery,
    role_assembler: RoleAssembler,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> RoleDto:
    current_user = await oauth2_provider.get_current_user()
    role = await access_policy_service.can_access_role(
        role_id=query.role_id, current_user_id=current_user.id
    )

    return await role_assembler.to_dto(role)
