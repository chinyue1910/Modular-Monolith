from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import DeviceAssembler
from ..dtos import DeviceDto


@dataclass
class GetDeviceQuery(Query[DeviceDto]):
    device_id: GenericUUID = field(metadata={"description": "The ID of the device to retrieve"})


@iot_infra_module.add_query_handler(GetDeviceQuery)
async def get_device(
    query: GetDeviceQuery,
    oauth2_provider: OAuth2Provider,
    device_assembler: DeviceAssembler,
    access_policy_service: AccessPolicyService,
) -> DeviceDto:
    current_user = await oauth2_provider.get_current_user()
    device_node = await access_policy_service.can_access_node(
        node_id=query.device_id, current_user_id=current_user.id
    )

    return await device_assembler.to_dto(device_node)
