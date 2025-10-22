from dataclasses import dataclass

from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.modules.iot_infra.application import iot_infra_module

from ...domain.repositories import PlantRepository
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.authentication.application.providers import OAuth2Provider
from ..assemblers import PlantAssembler
from ..dtos import PlantDto


@dataclass
class GetPlantQuery(Query[PlantDto]):
    plant_id: GenericUUID


@iot_infra_module.handler(GetPlantQuery)
async def get_plant(
    query: GetPlantQuery,
    oauth2_provider: OAuth2Provider,
    plant_repository: PlantRepository,
    plant_assembler: PlantAssembler,
) -> PlantDto:
    current_user = await oauth2_provider.get_current_user()
    plants = await plant_repository.get_by_user_id(query.current_user_id)
    plant = next((plant for plant in plants if plant.id == query.plant_id), None)
    if plant is None:
        raise ApplicationException(message="案場不存在或無權限存取", status_code=403)

    return await plant_assembler.to_dto(plant)
