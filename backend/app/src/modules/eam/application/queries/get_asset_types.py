from dataclasses import dataclass

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query

from ...domain.repositories import AssetTypeRepository
from ..dtos import AssetTypeDto


@dataclass(kw_only=True)
class GetAssetTypesQuery(Query[list[AssetTypeDto]]): ...


@eam_module.register_handler(GetAssetTypesQuery)
async def get_asset_types(asset_type_repository: AssetTypeRepository) -> list[AssetTypeDto]:
    asset_types = await asset_type_repository.get_all()
    return [AssetTypeDto(id=asset_type.id, name=asset_type.name) for asset_type in asset_types]
