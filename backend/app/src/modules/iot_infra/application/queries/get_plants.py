from dataclasses import asdict, dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import PlantRepository
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]): ...


@iot_infra_module.handler(GetPlantsQuery)
async def get_plants(
    pagination: PaginationQuery | None,
    plant_repository: PlantRepository,
    oauth2_provider: OAuth2Provider,
) -> list[PlantDto] | tuple[int, list[PlantDto]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        plants = await plant_repository.get_by_user_id(current_user.id)
        return [PlantDto(**asdict(plant)) for plant in plants]

    total, plants = await plant_repository.get_by_user_id(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [
        PlantDto(
            **asdict(plant),
            city=plant.address.city,
            country=plant.address.country,
            state=plant.address.state,
            address=plant.address.address,
            longitude=plant.location.longitude,
            latitude=plant.location.latitude,
        )
        for plant in plants
    ]
