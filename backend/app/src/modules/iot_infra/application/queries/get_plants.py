from dataclasses import dataclass

from src.modules.authentication.application.providers import CurrentUserProvider
from src.modules.authentication.domain.services import UserHierarchyService
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import PlantRepository
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]):
    user_id: GenericUUID


@iot_infra_module.handler(GetPlantsQuery)
async def get_plants(
    query: GetPlantsQuery,
    pagination: PaginationQuery | None,
    plant_repository: PlantRepository,
    plant_assembler: PlantAssembler,
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=query.user_id, current_user_id=current_user.id
    )

    if pagination is None:
        plants = await plant_repository.get_by_user_id(user.id)
        return [await plant_assembler.to_dto(plant) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        user.id, page=pagination.page, size=pagination.size
    )
    return total, [await plant_assembler.to_dto(plant) for plant in plants]
