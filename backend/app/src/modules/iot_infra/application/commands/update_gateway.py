from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateGatewayCommand(Command):
    gateway_id: GenericUUID
    name: str
    vendor: str | None = None
    description: str | None = None


@iot_infra_module.handler(UpdateGatewayCommand)
async def update_gateway(
    command: UpdateGatewayCommand,
    gateway_repository: GatewayRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    gateway = await access_policy_service.can_access_gateway(command.gateway_id, current_user.id)
    gateway.rename(command.name)
    gateway.update_vendor(command.vendor)
    gateway.update_description(command.description)
    await gateway_repository.persist(gateway)
