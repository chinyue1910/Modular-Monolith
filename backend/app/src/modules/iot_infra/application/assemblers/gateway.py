from dataclasses import asdict

from ...domain.entities import Gateway
from ...domain.repositories import PlantRepository
from ..dtos import GatewayDto


class GatewayAssembler:
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository = plant_repository

    async def to_dto(self, gateway: Gateway) -> GatewayDto:
        plant = await self._plant_repository.get_by_id(gateway.plant_id)

        return GatewayDto(
            **asdict(gateway),
            plant_id=plant.id,  # type: ignore
            plant_name=plant.name,  # type: ignore
            created_at=gateway.timestamp.created_at,
        )
