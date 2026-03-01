from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query, PaginationQuery
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID, DeviceTypeEnum

from ...domain.repositories import DeviceRepository, PlantRepository, SensorTagRepository
from ...domain.services import AccessPolicyService
from ..dtos import DeviceStatusDto, DeviceUptimeDto


@dataclass(kw_only=True)
class GetPlantDevicesStatusQuery(Query[list[DeviceStatusDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "設備所屬的廠區ID"})
    offset_minutes: int = field(metadata={"description": "與當前時間的偏移分鐘數"})
    start_time: datetime = field(init=False, metadata={"description": "開始時間"})
    end_time: datetime = field(init=False, metadata={"description": "結束時間"})
    connected: bool | None = field(default=None, metadata={"description": "設備是否 Online"})
    device_type: DeviceTypeEnum | None = field(default=None, metadata={"description": "設備類型"})
    node_id: GenericUUID | None = field(default=None, metadata={"description": "設備所屬的節點ID"})

    def __post_init__(self):
        if self.offset_minutes < 1:
            raise ApplicationException("offset_minutes must be positive")
        self.start_time = datetime.now().replace(second=0, microsecond=0) - timedelta(
            minutes=self.offset_minutes
        )
        self.end_time = datetime.now().replace(second=0, microsecond=0)


@iot_infra_module.register_handler(GetPlantDevicesStatusQuery)
async def get_plant_devices_status(
    query: GetPlantDevicesStatusQuery,
    pagination: PaginationQuery | None,
    device_repository: DeviceRepository,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    sensor_tag_repository: SensorTagRepository,
    current_user: CurrentUser,
) -> list[DeviceStatusDto] | tuple[int, list[DeviceStatusDto]]:
    if query.node_id:
        _ = await access_policy_service.can_access_node(
            node_id=query.node_id, current_user_id=current_user.id
        )
        devices = await device_repository.get_by_node_id(query.node_id, query.device_type)
    elif query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )
        devices = await device_repository.get_by_plant_id(query.plant_id, query.device_type)
    else:
        devices = await device_repository.get_by_user_id(current_user.id, query.device_type)

    time_series = await sensor_tag_repository.get_latest_values(
        [sensor_tag_id for device in devices for sensor_tag_id in device.sensor_tag_ids],
        query.start_time,
        query.end_time,
    )

    result = [
        DeviceStatusDto(
            id=device.id,
            name=device.name,
            device_category=device.device_category,
            plant_id=device.plant_id,
            plant_name=plant.name
            if (plant := await plant_repository.get_by_id(device.plant_id)) is not None
            else None,
            uptime=[
                DeviceUptimeDto(
                    timestamp=(
                        timestamp := datetime.now().replace(second=0, microsecond=0)
                        - timedelta(minutes=i)
                    ),
                    connected=any(
                        time_series[sensor_tag_id].get(timestamp) is not None
                        for sensor_tag_id in device.sensor_tag_ids
                    ),
                )
                for i in range(query.offset_minutes)
            ],
            updated_at=device.timestamp.updated_at,
        )
        for device in devices
    ]

    if query.connected is not None:
        result = [device for device in result if device.connected == query.connected]

    if pagination is not None:
        return len(result), result[
            pagination.size * (pagination.page - 1) : pagination.size * pagination.page
        ]

    return result
