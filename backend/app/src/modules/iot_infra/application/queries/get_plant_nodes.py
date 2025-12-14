from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum

from ...domain.repositories import NodeRepository
from ...domain.services import AccessPolicyService
from ..assemblers import NodeAssembler
from ..dtos import NodeDto


@dataclass
class GetPlantNodesQuery(Query[list[NodeDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter nodes"}
    )
    device_type: DeviceTypeEnum | None = field(
        default=None, metadata={"description": "The device type to filter nodes"}
    )


@iot_infra_module.add_query_handler(GetPlantNodesQuery)
async def get_plant_nodes(
    query: GetPlantNodesQuery,
    pagination: PaginationQuery | None,
    node_repository: NodeRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    node_assembler: NodeAssembler,
) -> list[NodeDto] | tuple[int, list[NodeDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        group_nodes = (
            await node_repository.get_by_plant_id_with_device_type(
                query.plant_id, query.device_type
            )
            if query.device_type
            else (
                await node_repository.get_by_plant_id(query.plant_id)
                if query.plant_id
                else await node_repository.get_by_user_id(current_user.id)
            )
        )
        return [await node_assembler.to_dto(group_node) for group_node in group_nodes]

    total, group_nodes = (
        await node_repository.get_by_plant_id_with_device_type(
            query.plant_id, query.device_type, page=pagination.page, size=pagination.size
        )
        if query.device_type
        else (
            await node_repository.get_by_plant_id(
                query.plant_id, page=pagination.page, size=pagination.size
            )
            if query.plant_id
            else await node_repository.get_by_user_id(
                current_user.id, page=pagination.page, size=pagination.size
            )
        )
    )
    return total, [await node_assembler.to_dto(group_node) for group_node in group_nodes]
