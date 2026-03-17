from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID, DeviceTypeEnum

from ...domain.repositories import DeviceRepository
from ...domain.services import AccessPolicyService
from ..assemblers import DeviceAssembler
from ..dtos import DeviceDto


@dataclass
class GetPlantDevicesQuery(Query[list[DeviceDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter devices"}
    )
    device_type: DeviceTypeEnum | None = field(
        default=None, metadata={"description": "The type of the device to filter devices"}
    )


@iot_infra_module.register_handler(GetPlantDevicesQuery)
async def get_plant_devices(
    query: GetPlantDevicesQuery,
    pagination: PaginationQuery | None,
    device_repository: DeviceRepository,
    access_policy_service: AccessPolicyService,
    device_assembler: DeviceAssembler,
    current_user: CurrentUser,
) -> list[DeviceDto] | tuple[int, list[DeviceDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        devices = (
            await device_repository.get_by_plant_id(query.plant_id, query.device_type)
            if query.plant_id
            else await device_repository.get_by_user_id(current_user.id, query.device_type)
        )
        return [await device_assembler.to_dto(device) for device in devices]

    total, devices = (
        await device_repository.get_by_plant_id(
            query.plant_id, query.device_type, page=pagination.page, size=pagination.size
        )
        if query.plant_id
        else await device_repository.get_by_user_id(
            current_user.id, query.device_type, page=pagination.page, size=pagination.size
        )
    )
    return total, [await device_assembler.to_dto(device) for device in devices]
