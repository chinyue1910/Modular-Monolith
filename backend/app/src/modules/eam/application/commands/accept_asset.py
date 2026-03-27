from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository
from ...domain.services import AccessPolicyService


@dataclass
class AcceptAssetCommand(Command):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(AcceptAssetCommand)
async def accept_asset(
    command: AcceptAssetCommand,
    asset_repository: AssetRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
):
    asset = await access_policy_service.can_access_asset(command.asset_id, current_user.id)
    asset.accept(current_user.id)
    await asset_repository.persist(asset)
