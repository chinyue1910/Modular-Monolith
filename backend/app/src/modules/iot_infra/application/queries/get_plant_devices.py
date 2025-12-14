from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import NodeRepository
from ...domain.services import AccessPolicyService
from ..assemblers import DeviceAssembler
from ..dtos import DeviceDto


@dataclass
class GetPlantDevicesQuery(Query[list[DeviceDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter devices"}
    )


@iot_infra_module.add_query_handler(GetPlantDevicesQuery)
async def get_plant_devices(
    query: GetPlantDevicesQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    node_repository: NodeRepository,
    access_policy_service: AccessPolicyService,
    device_assembler: DeviceAssembler,
) -> list[DeviceDto] | tuple[int, list[DeviceDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        device_nodes = (
            await node_repository.get_by_plant_id(query.plant_id, True)
            if query.plant_id
            else await node_repository.get_by_user_id(current_user.id, True)
        )
        return [await device_assembler.to_dto(device_node) for device_node in device_nodes]

    total, device_nodes = (
        await node_repository.get_by_plant_id(
            query.plant_id, True, page=pagination.page, size=pagination.size
        )
        if query.plant_id
        else await node_repository.get_by_user_id(
            current_user.id, True, page=pagination.page, size=pagination.size
        )
    )
    return total, [await device_assembler.to_dto(device_node) for device_node in device_nodes]
