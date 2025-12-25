from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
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
    node_assembler: NodeAssembler,
    access_policy_service: AccessPolicyService,
) -> NodeDto:
    assert query.trigger_by_id is not None
    group_node = await access_policy_service.can_access_node(
        node_id=query.node_id, current_user_id=query.trigger_by_id
    )

    return await node_assembler.to_dto(group_node)
