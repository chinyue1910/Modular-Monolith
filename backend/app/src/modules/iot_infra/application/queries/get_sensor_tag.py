from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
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
    sensor_tag_assembler: SensorTagAssembler,
    access_policy_service: AccessPolicyService,
) -> SensorTagDto:
    assert query.trigger_by_id is not None
    sensor_tag = await access_policy_service.can_access_sensor_tag(
        sensor_tag_id=query.sensor_tag_id, current_user_id=query.trigger_by_id
    )

    return await sensor_tag_assembler.to_dto(sensor_tag)
