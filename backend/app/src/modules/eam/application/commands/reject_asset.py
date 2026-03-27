from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository


@dataclass
class RejectAssetCommand(Command):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(RejectAssetCommand)
async def reject_asset(
    command: RejectAssetCommand, asset_repository: AssetRepository, current_user: CurrentUser
):
    if (asset := await asset_repository.get_by_id(command.asset_id)) is None:
        raise ApplicationException("查無此資產。", 404)

    asset.reject(current_user.id)
    await asset_repository.persist(asset)
