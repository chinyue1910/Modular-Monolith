from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import SensorTagRepository
from ...domain.services import AccessPolicyService
from ..assemblers import SensorTagAssembler
from ..dtos import SensorTagDto


@dataclass
class GetPlantSensorTagsQuery(Query[list[SensorTagDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter sensor_tags"}
    )


@iot_infra_module.add_query_handler(GetPlantSensorTagsQuery)
async def get_plant_sensor_tags(
    query: GetPlantSensorTagsQuery,
    pagination: PaginationQuery | None,
    sensor_tag_repository: SensorTagRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    sensor_tag_assembler: SensorTagAssembler,
) -> list[SensorTagDto] | tuple[int, list[SensorTagDto]]:
    current_user = await oauth2_provider.get_current_user()
    plant = (
        await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )
        if query.plant_id
        else None
    )

    if pagination is None:
        sensor_tags = (
            await sensor_tag_repository.get_by_plant_uid(plant_uid=plant.plant_uid)
            if plant
            else await sensor_tag_repository.get_by_user_id(current_user.id)
        )
        return [await sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags]

    total, sensor_tags = (
        await sensor_tag_repository.get_by_plant_uid(
            plant.plant_uid, page=pagination.page, size=pagination.size
        )
        if plant
        else await sensor_tag_repository.get_by_user_id(
            current_user.id, page=pagination.page, size=pagination.size
        )
    )
    return total, [await sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags]
