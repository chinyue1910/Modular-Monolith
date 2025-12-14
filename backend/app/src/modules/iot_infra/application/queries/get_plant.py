from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import PlantDto
from ..assemblers import PlantAssembler


@dataclass
class GetPlantQuery(Query[PlantDto]):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant to retrieve"})


@iot_infra_module.add_query_handler(GetPlantQuery)
async def get_plant(
    query: GetPlantQuery,
    plant_assembler: PlantAssembler,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> PlantDto:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )
    return await plant_assembler.to_dto(plant)
