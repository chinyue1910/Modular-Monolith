from ...domain.entities import Gateway
from ...domain.repositories import PlantRepository
from ..dtos import GatewayDto


class GatewayAssembler:
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, gateway: Gateway) -> GatewayDto:
        plant = await self._plant_repository.get_by_id(gateway.plant_id)

        return GatewayDto(
            **gateway.to_dict(
                exclude={"ip", "sensor_tag_ids", "connection_status_updated_at", "timestamp"}
            ),
            plant_name=plant.name if plant else None,
            created_at=gateway.timestamp.created_at,
        )
