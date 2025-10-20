from dataclasses import asdict

from ...domain.entities import Plant
from ...domain.repositories import UserRepository
from ..dtos import PlantDto


class PlantAssembler:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def to_dto(self, plant: Plant) -> PlantDto:
        user = (
            await self.user_repository.get_by_id(plant.created_by_id)
            if plant.created_by_id
            else None
        )
        return PlantDto(
            **asdict(plant),
            creator=user.name if user else None,
        )
