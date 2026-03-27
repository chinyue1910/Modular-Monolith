from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository, SensorTagRepository
from ...domain.services import AccessPolicyService
from ..dtos import DeviceStatusDto, DeviceUptimeDto


@dataclass
class GetDeviceUptimeQuery(Query[DeviceStatusDto]):
    device_id: GenericUUID = field(metadata={"description": "設備ID"})
    start_date: date = field(metadata={"description": "開始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    start_at: datetime = field(init=False, metadata={"description": "開始時間"})
    end_at: datetime = field(init=False, metadata={"description": "結束時間"})

    def __post_init__(self):
        self.start_at = datetime.combine(self.start_date, datetime.min.time())
        self.end_at = datetime.combine(self.end_date, datetime.max.time())


@iot_infra_module.register_handler(GetDeviceUptimeQuery)
async def get_device_uptime(
    query: GetDeviceUptimeQuery,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    sensor_tag_repository: SensorTagRepository,
    current_user: CurrentUser,
) -> DeviceStatusDto:
    device = await access_policy_service.can_access_device(
        device_id=query.device_id, current_user_id=current_user.id
    )

    time_series = await sensor_tag_repository.get_latest_values(
        device.sensor_tag_ids, query.start_at, query.end_at
    )

    return DeviceStatusDto(
        id=device.id,
        name=device.name,
        device_category=device.device_category,
        plant_id=device.plant_id,
        plant_name=plant.name
        if (plant := await plant_repository.get_by_id(device.plant_id)) is not None
        else None,
        uptime=[
            DeviceUptimeDto(
                timestamp=(timestamp := query.start_at + timedelta(minutes=i)),
                connected=any(
                    time_series[sensor_tag_id].get(timestamp) is not None
                    for sensor_tag_id in device.sensor_tag_ids
                ),
            )
            for i in range(((query.end_date - query.start_date).days + 1) * 60 * 24)
        ],
        updated_at=device.timestamp.updated_at,
    )
