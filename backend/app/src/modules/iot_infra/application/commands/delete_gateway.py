from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteGatewayCommand(Command):
    gateway_id: GenericUUID = field(metadata={"description": "The ID of the gateway to be deleted"})


@iot_infra_module.add_command_handler(DeleteGatewayCommand)
async def delete_gateway(
    command: DeleteGatewayCommand,
    gateway_repository: GatewayRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    gateway = await access_policy_service.can_access_gateway(
        gateway_id=command.gateway_id, current_user_id=current_user.id
    )
    if len(gateway.sensor_tag_ids) > 0:
        raise ApplicationException("無法刪除 Gateway，因為它仍然有關聯的 SensorTag", 400)

    await gateway_repository.remove(gateway)
