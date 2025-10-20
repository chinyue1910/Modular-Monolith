from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.queries import PaginationQuery
from src.seedwork.application.queries import Query

from ...domain.repositories import PlantRepository
from ...domain.value_objects import UserId
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]):
    current_user_id: UserId


@iot_infra_module.handler(GetPlantsQuery)
async def get_plants(
    query: GetPlantsQuery,
    pagination: PaginationQuery | None,
    plant_repository: PlantRepository,
    plant_assembler: PlantAssembler,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    if pagination is None:
        plants = await plant_repository.get_by_user_id(query.current_user_id)
        return [await plant_assembler.to_dto(plant) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        query.current_user_id, page=pagination.page, size=pagination.size
    )
    return total, [await plant_assembler.to_dto(plant) for plant in plants]
