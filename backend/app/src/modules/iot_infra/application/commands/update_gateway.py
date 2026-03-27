from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateGatewayCommand(Command):
    gateway_id: GenericUUID = field(metadata={"description": "收集器 ID"})
    description: str | None = field(metadata={"description": "收集器描述"}, default=None)


@iot_infra_module.register_handler(UpdateGatewayCommand)
async def update_gateway(
    command: UpdateGatewayCommand,
    gateway_repository: GatewayRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    gateway = await access_policy_service.can_access_gateway(command.gateway_id, current_user.id)
    gateway.update_description(command.description)
    await gateway_repository.persist(gateway)
