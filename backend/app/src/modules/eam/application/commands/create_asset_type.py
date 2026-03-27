from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import AssetType
from ...domain.repositories import AssetTypeRepository


@dataclass(kw_only=True)
class CreateAssetTypeCommand(Command):
    name: str = field(metadata={"description": "資產類別名稱"})


@eam_module.register_handler(CreateAssetTypeCommand)
async def create_asset_type(
    command: CreateAssetTypeCommand, asset_type_repository: AssetTypeRepository
):
    if (asset_type := await asset_type_repository.get_by_name(command.name)) is not None:
        raise ApplicationException("資產類別已存在。", 400)

    asset_type = AssetType.create(name=command.name)
    await asset_type_repository.add(asset_type)
