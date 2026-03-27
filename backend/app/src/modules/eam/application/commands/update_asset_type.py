from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import AssetTypeRepository


@dataclass(kw_only=True)
class UpdateAssetTypeCommand(Command):
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別ID"})
    name: str = field(metadata={"description": "資產類別名稱"})


@eam_module.register_handler(UpdateAssetTypeCommand)
async def update_asset_type(
    command: UpdateAssetTypeCommand, asset_type_repository: AssetTypeRepository
):
    if (asset_type := await asset_type_repository.get_by_id(command.asset_type_id)) is None:
        raise ApplicationException("資產類別不存在。", 404)

    if (
        asset_type.name != command.name
        and await asset_type_repository.get_by_name(command.name) is not None
    ):
        raise ApplicationException("資產類別已存在。", 400)

    asset_type.update(name=command.name)
    await asset_type_repository.persist(asset_type)
