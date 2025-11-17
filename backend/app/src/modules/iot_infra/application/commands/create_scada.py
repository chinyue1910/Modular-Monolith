from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import Scada
from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateScadaCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant"})
    name: str = field(metadata={"description": "The name of the SCADA system"})
    active: bool = field(
        default=True, metadata={"description": "Whether the SCADA system is active"}
    )
    page: str = field(metadata={"description": "The page of the SCADA system"})
    path: str = field(metadata={"description": "The path of the SCADA system"})


@iot_infra_module.add(CreateScadaCommand)
async def create_scada(
    command: CreateScadaCommand,
    scada_repository: ScadaRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    scada = Scada.create(
        name=command.name,
        plant_id=command.plant_id,
        page=command.page,
        path=command.path,
        active=command.active,
        created_by_id=current_user.id,
    )
    await scada_repository.add(scada)
