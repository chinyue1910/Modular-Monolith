from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteSensorTagCommand(Command):
    sensor_tag_id: GenericUUID = field(metadata={"description": "The ID of the sensor_tag to be deleted"})


@iot_infra_module.add(DeleteSensorTagCommand)
async def delete_sensor_tag(
    command: DeleteSensorTagCommand,
    sensor_tag_repository: SensorTagRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    sensor_tag = await access_policy_service.can_access_sensor_tag(
        sensor_tag_id=command.sensor_tag_id, current_user_id=current_user.id
    )
    await sensor_tag_repository.remove(sensor_tag)
