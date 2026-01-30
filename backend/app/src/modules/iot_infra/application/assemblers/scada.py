from ...domain.entities import Scada
from ...domain.repositories import PlantRepository
from ..dtos import ScadaDto


class ScadaAssembler:
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, scada: Scada) -> ScadaDto:
        plant = await self._plant_repository.get_by_id(scada.plant_id)

        return ScadaDto(
            id=scada.id,
            name=scada.name,
            active=scada.active,
            json_setting=scada.json_setting,
            page=scada.route.page,
            path=scada.route.path,
            creator=scada.creator.name if scada.creator else None,
            created_at=scada.timestamp.created_at,
            plant_id=scada.plant_id,
            plant_name=plant.name if plant else None,
        )
