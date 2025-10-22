from dataclasses import asdict, dataclass

from src.modules.authentication.application import authentication_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query

from ...domain.repositories import RoleRepository
from ..dtos import PlantDto


@dataclass
class GetPlantsQuery(Query[list[PlantDto]]): ...


@authentication_module.handler(GetPlantsQuery)
async def get_plants(
    role_repository: RoleRepository, oauth2_provider: OAuth2Provider
) -> list[PlantDto]:
    current_user = await oauth2_provider.get_current_user()
    roles = await role_repository.get_by_user_id(current_user.id)
    plants = {plant.id: plant for role in roles for plant in role.plants}

    return [PlantDto(**asdict(plant)) for plant in plants.values()]
