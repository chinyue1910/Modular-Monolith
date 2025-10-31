from dataclasses import asdict

from ...domain.entities import Plant
from ...domain.repositories import PlantRepository
from ..dtos import PlantDto


class PlantAssembler:
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository = plant_repository

    async def to_dto(self, plant: Plant) -> PlantDto:
        return PlantDto(
            **asdict(plant),
            city=plant.address.city,
            country=plant.address.country,
            state=plant.address.state,
            address=plant.address.address,
            longitude=plant.location.longitude,
            latitude=plant.location.latitude,
        )
