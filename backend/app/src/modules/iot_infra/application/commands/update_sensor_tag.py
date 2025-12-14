from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateSensorTagCommand(Command):
    sensor_tag_id: GenericUUID = field(
        metadata={"description": "The ID of the sensor tag to be updated"}
    )
    name: str = field(metadata={"description": "The new name of the sensor tag"})
    control: bool | None = field(
        default=None, metadata={"description": "Indicates whether the sensor tag is controllable"}
    )


@iot_infra_module.add_command_handler(UpdateSensorTagCommand)
async def update_sensor_tag(
    command: UpdateSensorTagCommand,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    sensor_tag = await access_policy_service.can_access_sensor_tag(
        command.sensor_tag_id, current_user.id
    )
    sensor_tag.rename(command.name)
    match command.control:
        case True:
            sensor_tag.enable_control()
        case False:
            sensor_tag.disable_control()
        case None:
            pass
    await sensor_tag_repository.persist(sensor_tag)
