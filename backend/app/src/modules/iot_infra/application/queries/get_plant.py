from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantQuery(Query[PlantDto]):
    plant_id: GenericUUID


@iot_infra_module.handler(GetPlantQuery)
async def get_plant(
    query: GetPlantQuery,
    oauth2_provider: OAuth2Provider,
    plant_assembler: PlantAssembler,
    access_policy_service: AccessPolicyService,
) -> PlantDto:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )
    return await plant_assembler.to_dto(plant)
