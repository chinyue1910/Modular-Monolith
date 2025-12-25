from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import PlantRepository
from ..dtos import PlantDto
from ..assemblers import PlantAssembler


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]): ...


@iot_infra_module.add_query_handler(GetPlantsQuery)
async def get_plants(
    query: GetPlantsQuery,
    pagination: PaginationQuery | None,
    plant_assembler: PlantAssembler,
    plant_repository: PlantRepository,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    assert query.trigger_by_id is not None
    if pagination is None:
        plants = await plant_repository.get_by_user_id(query.trigger_by_id)
        return [await plant_assembler.to_dto(plant) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        query.trigger_by_id, page=pagination.page, size=pagination.size
    )
    return total, [await plant_assembler.to_dto(plant) for plant in plants]
