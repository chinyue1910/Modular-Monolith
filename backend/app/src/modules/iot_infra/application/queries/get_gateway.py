from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import GatewayAssembler
from ..dtos import GatewayDto


@dataclass
class GetGatewayQuery(Query[GatewayDto]):
    gateway_id: GenericUUID = field(metadata={"description": "The ID of the gateway to retrieve"})


@iot_infra_module.add_query_handler(GetGatewayQuery)
async def get_gateway(
    query: GetGatewayQuery,
    oauth2_provider: OAuth2Provider,
    gateway_assembler: GatewayAssembler,
    access_policy_service: AccessPolicyService,
) -> GatewayDto:
    current_user = await oauth2_provider.get_current_user()
    gateway = await access_policy_service.can_access_gateway(
        gateway_id=query.gateway_id, current_user_id=current_user.id
    )

    return await gateway_assembler.to_dto(gateway)
