from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import NodeAssembler
from ..dtos import NodeDto


@dataclass
class GetNodeQuery(Query[NodeDto]):
    node_id: GenericUUID = field(metadata={"description": "The ID of the node to retrieve"})


@iot_infra_module.add_query_handler(GetNodeQuery)
async def get_node(
    query: GetNodeQuery,
    oauth2_provider: OAuth2Provider,
    node_assembler: NodeAssembler,
    access_policy_service: AccessPolicyService,
) -> NodeDto:
    current_user = await oauth2_provider.get_current_user()
    group_node = await access_policy_service.can_access_node(
        node_id=query.node_id, current_user_id=current_user.id
    )

    return await node_assembler.to_dto(group_node)
