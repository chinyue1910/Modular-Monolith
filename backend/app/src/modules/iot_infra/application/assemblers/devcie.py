from ...domain.entities import Device
from ...domain.repositories import DeviceRepository, PlantRepository, SensorTagRepository
from ..dtos import DeviceDto
from .sensor_tag import SensorTagAssembler


class DeviceAssembler:
    def __init__(
        self,
        device_repository: DeviceRepository,
        plant_repository: PlantRepository,
        sensor_tag_repository: SensorTagRepository,
        sensor_tag_assembler: SensorTagAssembler,
    ):
        self._device_repository: DeviceRepository = device_repository
        self._plant_repository: PlantRepository = plant_repository
        self._sensor_tag_repository: SensorTagRepository = sensor_tag_repository
        self._sensor_tag_assembler: SensorTagAssembler = sensor_tag_assembler

    async def to_dto(self, device: Device) -> DeviceDto:
        plant = await self._plant_repository.get_by_id(device.plant_id)
        sensor_tags = await self._sensor_tag_repository.get_by_ids(device.sensor_tag_ids)

        return DeviceDto(
            id=device.id,
            name=device.name,
            device_category=device.device_category,
            plant_id=device.plant_id,
            plant_name=plant.name if plant else None,
            sensor_tags=[
                await self._sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags
            ],
            creator=device.creator.name if device.creator else None,
            updated_at=device.timestamp.updated_at,
        )
