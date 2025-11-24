from ...domain.entities import Device
from ...domain.repositories import DeviceRepository, PlantRepository, SensorTagRepository
from ..dtos import DeviceDto
from .sensor_tag import SensorTagAssembler


class DeviceAssembler:
    def __init__(
        self,
        plant_repository: PlantRepository,
        device_repository: DeviceRepository,
        sensor_tag_repository: SensorTagRepository,
        sensor_tag_assembler: SensorTagAssembler,
    ):
        self._plant_repository = plant_repository
        self._device_repository = device_repository
        self._sensor_tag_repository = sensor_tag_repository
        self._sensor_tag_assembler = sensor_tag_assembler

    async def to_dto(self, device: Device) -> DeviceDto:
        plant = await self._plant_repository.get_by_id(device.plant_id)
        sensor_tags = await self._sensor_tag_repository.get_by_ids(device.sensor_tag_ids)

        return DeviceDto(
            **device.to_dict(exclude={"sensor_tag_ids", "creator", "timestamp"}),
            plant_name=plant.name,  # type: ignore
            sensor_tags=[
                await self._sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags
            ],
            creator=device.creator.name if device.creator else None,
        )
