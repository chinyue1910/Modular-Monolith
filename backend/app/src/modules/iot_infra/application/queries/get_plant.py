from dataclasses import asdict, dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import PlantDto


@dataclass
class GetPlantQuery(Query[PlantDto]):
    plant_id: GenericUUID


@iot_infra_module.handler(GetPlantQuery)
async def get_plant(
    query: GetPlantQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> PlantDto:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )
    return PlantDto(
        **asdict(plant),
        city=plant.address.city,
        country=plant.address.country,
        state=plant.address.state,
        address=plant.address.address,
        longitude=plant.location.longitude,
        latitude=plant.location.latitude,
    )
