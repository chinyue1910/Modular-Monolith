from ...domain.entities import Plant
from ..dtos import PlantDto


class PlantAssembler:
    async def to_dto(self, plant: Plant) -> PlantDto:
        return PlantDto(
            id=plant.id,
            plant_uid=plant.plant_uid,
            name=plant.name,
            city=plant.address.city,
            country=plant.address.country,
            state=plant.address.state,
            address=plant.address.address,
            longitude=plant.location.longitude,
            latitude=plant.location.latitude,
            creator=plant.creator.name if plant.creator else None,
            created_at=plant.timestamp.created_at,
        )
