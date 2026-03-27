from dataclasses import dataclass

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import AssetRepository, CustodianRepository
from ..dtos import CustodianDto


@dataclass(kw_only=True)
class GetAssetCustodiansQuery(Query[list[CustodianDto]]): ...


@eam_module.register_handler(GetAssetCustodiansQuery)
async def get_asset_custodians(
    asset_repository: AssetRepository,
    custodian_repository: CustodianRepository,
    current_user: CurrentUser,
) -> list[CustodianDto]:
    custodians = await custodian_repository.get_all()
    custodian_map = {custodian.id: custodian.name for custodian in custodians}
    assets = await asset_repository.get_by_user_id(current_user.id)
    return [
        CustodianDto(id=asset.custodian_id, name=custodian_map[asset.custodian_id])
        for asset in assets
        if asset.custodian_id
    ]
