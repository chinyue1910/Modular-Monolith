from ...domain.entities import Tag
from ...domain.repositories import PlantRepository, GatewayRepository
from ..dtos import TagDto


class TagAssembler:
    def __init__(self, plant_repository: PlantRepository, gateway_repository: GatewayRepository):
        self._plant_repository = plant_repository
        self._gateway_repository = gateway_repository

    async def to_dto(self, tag: Tag) -> TagDto:
        plant = await self._plant_repository.get_by_plant_uid(tag.plant_uid)  # type: ignore
        gateway = (
            await self._gateway_repository.get_by_id(tag.gateway_id) if tag.gateway_id else None
        )

        return TagDto(
            **tag.to_dict(exclude={"plant_uid", "gateway_id", "timestamp"}),
            plant_id=plant.id if plant else None,
            plant_name=plant.name if plant else None,
            gateway_name=gateway.name,  # type: ignore
            created_at=tag.timestamp.created_at,
            updated_at=tag.timestamp.updated_at,
        )
