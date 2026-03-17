from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AlertRecordRepository, PlantRepository
from ...domain.services import AccessPolicyService
from ..dtos import DeviceDto


@dataclass
class GetAlertRecordDevices(Query[list[DeviceDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})


@alarm_module.register_handler(GetAlertRecordDevices)
async def get_alert_record_devices(
    query: GetAlertRecordDevices,
    alert_record_repository: AlertRecordRepository,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[DeviceDto]:
    alert_records = (
        await alert_record_repository.get_by_plant_id(plant_id=query.plant_id)
        if query.plant_id
        else await alert_record_repository.get_by_user_id(user_id=current_user.id)
    )

    if query.plant_id:
        plants = [await access_policy_service.can_access_plant(query.plant_id, current_user.id)]
    else:
        plants = await plant_repository.get_by_user_id(user_id=current_user.id)

    device_map = {
        sensor_tag.device_id: DeviceDto(
            id=sensor_tag.device_id,
            name=sensor_tag.device_name,
            plant_name=plant.name,
        )
        for plant in plants
        if plant.name
        for sensor_tag in plant.sensor_tags
        if sensor_tag.device_id and sensor_tag.device_name
    }

    device_ids = {
        observed_value.sensor_tag.device_id
        for alert_record in alert_records
        for observed_value in alert_record.observed_values
        if observed_value.sensor_tag.device_id
    }

    return [device_dto for device_id, device_dto in device_map.items() if device_id in device_ids]
