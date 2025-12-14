from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteScadaCommand(Command):
    scada_id: GenericUUID = field(
        metadata={"description": "The ID of the SCADA system to be deleted"}
    )


@iot_infra_module.add_command_handler(DeleteScadaCommand)
async def delete_scada(
    command: DeleteScadaCommand,
    scada_repository: ScadaRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    scada = await access_policy_service.can_access_scada(
        scada_id=command.scada_id, current_user_id=current_user.id
    )
    await scada_repository.remove(scada)
