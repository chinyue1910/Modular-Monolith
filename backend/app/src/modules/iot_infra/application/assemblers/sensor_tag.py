from ...domain.entities import SensorTag
from ...domain.repositories import GatewayRepository, PlantRepository
from ..dtos import SensorTagDto


class SensorTagAssembler:
    def __init__(self, plant_repository: PlantRepository, gateway_repository: GatewayRepository):
        self._plant_repository: PlantRepository = plant_repository
        self._gateway_repository: GatewayRepository = gateway_repository

    async def to_dto(self, sensor_tag: SensorTag) -> SensorTagDto:
        plant = await self._plant_repository.get_by_plant_uid(sensor_tag.topic.plant_uid)
        gateway = (
            await self._gateway_repository.get_by_id(sensor_tag.gateway_id)
            if sensor_tag.gateway_id
            else None
        )

        return SensorTagDto(
            id=sensor_tag.id,
            name=sensor_tag.name,
            data_type=sensor_tag.data_type,
            topic=sensor_tag.topic.topic,
            plant_id=plant.id if plant else None,
            plant_name=plant.name if plant else None,
            gateway_id=sensor_tag.gateway_id,
            gateway_name=gateway.name if gateway else None,
            created_at=sensor_tag.timestamp.created_at,
            updated_at=sensor_tag.timestamp.updated_at,
        )
