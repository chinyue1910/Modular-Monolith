from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateGatewayCommand(Command):
    gateway_id: GenericUUID = field(metadata={"description": "The ID of the gateway to be updated"})
    description: str | None = field(
        metadata={"description": "The new description of the gateway"}, default=None
    )


@iot_infra_module.add_command_handler(UpdateGatewayCommand)
async def update_gateway(
    command: UpdateGatewayCommand,
    gateway_repository: GatewayRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None
    gateway = await access_policy_service.can_access_gateway(
        command.gateway_id, command.trigger_by_id
    )
    gateway.update_description(command.description)
    await gateway_repository.persist(gateway)
