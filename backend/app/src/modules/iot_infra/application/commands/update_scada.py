from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateScadaCommand(Command):
    scada_id: GenericUUID = field(metadata={"description": "SCADA ID"})
    name: str = field(metadata={"description": "SCADA 名稱"})
    active: bool = field(metadata={"description": "SCADA 狀態"}, default=True)
    page: str = field(metadata={"description": "SCADA 頁面"})
    path: str = field(metadata={"description": "SCADA 路徑"})
    json_setting: str | None = field(metadata={"description": "SCADA JSON 設定"}, default=None)


@iot_infra_module.register_handler(UpdateScadaCommand)
async def update_scada(
    command: UpdateScadaCommand,
    scada_repository: ScadaRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    scada = await access_policy_service.can_access_scada(command.scada_id, current_user.id)
    scada.rename(command.name)
    if command.active:
        scada.activate()
    else:
        scada.deactivate()
    scada.update_route(page=command.page, path=command.path)
    scada.update_json_setting(json_setting=command.json_setting)
    await scada_repository.persist(scada)
