from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import AssetTypeRepository


@dataclass(kw_only=True)
class DeleteAssetTypeCommand(Command):
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別ID"})


@eam_module.register_handler(DeleteAssetTypeCommand)
async def delete_asset_type(
    command: DeleteAssetTypeCommand, asset_type_repository: AssetTypeRepository
):
    if (asset_type := await asset_type_repository.get_by_id(command.asset_type_id)) is None:
        raise ApplicationException("資產類別不存在。", 404)

    await asset_type_repository.remove(asset_type)
