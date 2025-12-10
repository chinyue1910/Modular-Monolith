from ...domain.entities import Gateway
from ...domain.repositories import PlantRepository
from ..dtos import GatewayDto
from src.seedwork.application.exceptions import ApplicationException


class GatewayAssembler:
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository = plant_repository

    async def to_dto(self, gateway: Gateway) -> GatewayDto:
        plant = await self._plant_repository.get_by_id(gateway.plant_id)
        if plant is None:
            raise ApplicationException("Gateway 所屬的案場不存在", 400)

        return GatewayDto(
            **gateway.to_dict(exclude={"ip", "sensor_tag_ids", "timestamp"}),
            plant_name=plant.name,
            created_at=gateway.timestamp.created_at,
        )
