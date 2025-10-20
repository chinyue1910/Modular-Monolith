from dataclasses import dataclass

from src.seedwork.application.queries import PaginationQuery, Query
from src.modules.scada.application import scada_module

from ...domain.repositories import ScadaRepository
from ...domain.value_objects import PlantId, UserId
from ..dtos import ScadaDto


@dataclass
class GetPlantScadasQuery(Query[list[ScadaDto]]):
    plant_id: PlantId
    current_user_id: UserId


@scada_module.handler(GetPlantScadasQuery)
async def get_plant_scadas(
    query: GetPlantScadasQuery,
    pagination: PaginationQuery | None,
    scada_repository: ScadaRepository,
) -> list[ScadaDto] | tuple[int, list[ScadaDto]]:
    pass