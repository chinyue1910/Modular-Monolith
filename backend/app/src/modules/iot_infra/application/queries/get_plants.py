from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import PlantRepository
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]): ...


@iot_infra_module.register_handler(GetPlantsQuery)
async def get_plants(
    pagination: PaginationQuery | None,
    plant_assembler: PlantAssembler,
    plant_repository: PlantRepository,
    current_user: CurrentUser,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    if pagination is None:
        plants = await plant_repository.get_by_user_id(current_user.id)
        return [await plant_assembler.to_dto(plant) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [await plant_assembler.to_dto(plant) for plant in plants]
