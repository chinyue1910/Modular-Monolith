from dataclasses import dataclass, asdict

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.scada.application import scada_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import ScadaRepository
from ..dtos import ScadaDto


@dataclass
class GetPlantScadasQuery(Query[list[ScadaDto]]):
    plant_id: GenericUUID


@scada_module.handler(GetPlantScadasQuery)
async def get_plant_scadas(
    query: GetPlantScadasQuery,
    pagination: PaginationQuery | None,
    scada_repository: ScadaRepository,
    oauth2_provider: OAuth2Provider,
) -> list[ScadaDto] | tuple[int, list[ScadaDto]]:
    current_user = await oauth2_provider.get_current_user()
    if pagination is None:
        scadas = await scada_repository.get_by_plant_id(query.plant_id)
        return [ScadaDto(**asdict(scada)) for scada in scadas]

    total, scadas = await scada_repository.get_by_plant_id(
        query.plant_id, page=pagination.page, size=pagination.size
    )
    return total, [ScadaDto(**asdict(scada)) for scada in scadas]
