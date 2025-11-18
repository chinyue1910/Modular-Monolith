from ...domain.entities import SensorTag
from ...domain.repositories import PlantRepository, GatewayRepository
from ..dtos import SensorTagDto


class SensorTagAssembler:
    def __init__(self, plant_repository: PlantRepository, gateway_repository: GatewayRepository):
        self._plant_repository = plant_repository
        self._gateway_repository = gateway_repository

    async def to_dto(self, sensor_tag: SensorTag) -> SensorTagDto:
        plant = await self._plant_repository.get_by_plant_uid(sensor_tag.plant_uid)  # type: ignore
        gateway = (
            await self._gateway_repository.get_by_id(sensor_tag.gateway_id) if sensor_tag.gateway_id else None
        )

        return SensorTagDto(
            **sensor_tag.to_dict(exclude={"plant_uid", "gateway_id", "timestamp"}),
            plant_id=plant.id if plant else None,
            plant_name=plant.name if plant else None,
            gateway_name=gateway.name,  # type: ignore
            created_at=sensor_tag.timestamp.created_at,
            updated_at=sensor_tag.timestamp.updated_at,
        )
