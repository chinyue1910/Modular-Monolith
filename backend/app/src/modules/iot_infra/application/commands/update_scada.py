from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateScadaCommand(Command):
    scada_id: GenericUUID
    name: str
    active: bool = True
    page: str
    path: str
    json_setting: str | None = None


@iot_infra_module.handler(UpdateScadaCommand)
async def update_scada(
    command: UpdateScadaCommand,
    scada_repository: ScadaRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    scada = await access_policy_service.can_access_scada(command.scada_id, current_user.id)
    scada.rename(command.name)
    if command.active:
        scada.activate()
    else:
        scada.deactivate()
    scada.update_route(page=command.page, path=command.path)
    scada.update_json_setting(json_setting=command.json_setting)
    await scada_repository.persist(scada)
