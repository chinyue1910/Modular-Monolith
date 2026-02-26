from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import DeviceRepository, PlantRepository
from ...domain.services import AccessPolicyService
from ..dtos import DeviceUptimeDto
from ..services import RawDataService


@dataclass
class GetDeviceStatusQuery(Query[list[DeviceUptimeDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter devices"}
    )


@iot_infra_module.register_handler(GetDeviceStatusQuery)
async def get_device_status(
    query: GetDeviceStatusQuery,
    device_repository: DeviceRepository,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    raw_data_service: RawDataService,
    current_user: CurrentUser,
) -> list[DeviceUptimeDto]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    devices = (
        await device_repository.get_by_plant_id(query.plant_id)
        if query.plant_id
        else await device_repository.get_by_user_id(current_user.id)
    )

    time_series = await raw_data_service.get_latest_values(
        [sensor_tag_id for device in devices for sensor_tag_id in device.sensor_tag_ids]
    )

    return [
        DeviceUptimeDto(
            id=device.id,
            name=device.name,
            device_category=device.device_category,
            plant_id=device.plant_id,
            plant_name=plant.name
            if (plant := await plant_repository.get_by_id(device.plant_id)) is not None
            else None,
            status=any(time_series[sensor_tag_id] for sensor_tag_id in device.sensor_tag_ids),
            updated_at=device.timestamp.updated_at,
        )
        for device in devices
    ]
