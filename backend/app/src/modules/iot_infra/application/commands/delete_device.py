from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import DeviceRepository, SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteDeviceCommand(Command):
    device_id: GenericUUID = field(metadata={"description": "The ID of the device to be deleted"})


@iot_infra_module.add(DeleteDeviceCommand)
async def delete_device(
    command: DeleteDeviceCommand,
    device_repository: DeviceRepository,
    sensor_tag_repository: SensorTagRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    device = await access_policy_service.can_access_device(
        device_id=command.device_id, current_user_id=current_user.id
    )
    await device_repository.remove(device)

    sensor_tags = await sensor_tag_repository.get_by_ids(device.sensor_tag_ids)
    for sensor_tag in sensor_tags:
        sensor_tag.detach_from_device()
    await sensor_tag_repository.persist_all()
