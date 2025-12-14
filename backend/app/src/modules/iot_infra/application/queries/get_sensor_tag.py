from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import SensorTagAssembler
from ..dtos import SensorTagDto


@dataclass
class GetSensorTagQuery(Query[SensorTagDto]):
    sensor_tag_id: GenericUUID = field(
        metadata={"description": "The ID of the sensor_tag to retrieve"}
    )


@iot_infra_module.add_query_handler(GetSensorTagQuery)
async def get_sensor_tag(
    query: GetSensorTagQuery,
    oauth2_provider: OAuth2Provider,
    sensor_tag_assembler: SensorTagAssembler,
    access_policy_service: AccessPolicyService,
) -> SensorTagDto:
    current_user = await oauth2_provider.get_current_user()
    sensor_tag = await access_policy_service.can_access_sensor_tag(
        sensor_tag_id=query.sensor_tag_id, current_user_id=current_user.id
    )

    return await sensor_tag_assembler.to_dto(sensor_tag)
