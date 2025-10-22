from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import PlantRepository
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]):


@iot_infra_module.handler(GetPlantsQuery)
async def get_plants(
    query: GetPlantsQuery,
    pagination: PaginationQuery | None,
    plant_repository: PlantRepository,
    plant_assembler: PlantAssembler,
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
