from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import GatewayAssembler
from ..dtos import GatewayDto


@dataclass
class GetGatewayQuery(Query[GatewayDto]):
    gateway_id: GenericUUID = field(metadata={"description": "The ID of the gateway to retrieve"})


@iot_infra_module.register_handler(GetGatewayQuery)
async def get_gateway(
    query: GetGatewayQuery,
    gateway_assembler: GatewayAssembler,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> GatewayDto:
    gateway = await access_policy_service.can_access_gateway(
        gateway_id=query.gateway_id, current_user_id=current_user.id
    )

    return await gateway_assembler.to_dto(gateway)
