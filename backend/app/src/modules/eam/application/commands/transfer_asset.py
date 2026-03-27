from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository
from ...domain.services import AccessPolicyService


@dataclass
class TransferAssetCommand(Command):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})
    custodian_id: GenericUUID = field(metadata={"description": "保管人ID"})


@eam_module.register_handler(TransferAssetCommand)
async def transfer_asset(
    command: TransferAssetCommand,
    asset_repository: AssetRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
):
    asset = await access_policy_service.can_dispose_asset(command.asset_id, current_user.id)

    _ = await access_policy_service.can_access_depository(asset.depository.id, command.custodian_id)

    asset.transfer(custodian_id=command.custodian_id)
    await asset_repository.persist(asset)
