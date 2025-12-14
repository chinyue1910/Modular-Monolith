from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import PlantRepository
from ..dtos import PlantDto
from ..assemblers import PlantAssembler


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]): ...


@iot_infra_module.add_query_handler(GetPlantsQuery)
async def get_plants(
    pagination: PaginationQuery | None,
    plant_assembler: PlantAssembler,
    plant_repository: PlantRepository,
    oauth2_provider: OAuth2Provider,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        plants = await plant_repository.get_by_user_id(current_user.id)
        return [await plant_assembler.to_dto(plant) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [await plant_assembler.to_dto(plant) for plant in plants]
